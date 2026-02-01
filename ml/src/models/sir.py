"""SIR compartment classifier for market dynamics.

Classifies LSOAs into epidemiological compartments based on
price dynamics and market behavior:

- S (Susceptible): Areas not yet experiencing growth
- I (Infected): Areas currently in rapid growth phase
- R (Recovered): Areas that have peaked and stabilized

This models the "contagion" of gentrification and price growth
across neighboring areas.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger


class Compartment(str, Enum):
    """SIR compartment classification."""

    SUSCEPTIBLE = "S"
    INFECTED = "I"
    RECOVERED = "R"


@dataclass
class LSOAClassification:
    """SIR classification result for a single LSOA."""

    lsoa_code: str
    compartment: Compartment
    transition_prob: float  # Probability of S→I
    price_growth_1y: float  # 1-year price growth rate
    price_growth_3y: float  # 3-year price growth rate
    market_heat: float  # Combined heat metric (0-1)
    anomaly_score: float  # Deviation from predicted (negative = undervalued)


@dataclass
class SIRClassifier:
    """SIR compartment classifier for LSOA market dynamics.

    Classification logic:
    - Susceptible (S): Low recent growth (<5%), stable or slight decline
    - Infected (I): High current growth (>10%), rapidly rising
    - Recovered (R): Growth slowing after peak, stabilizing

    Attributes:
        growth_threshold_s_to_i: Growth rate threshold for S→I transition
        growth_threshold_i_to_r: Growth rate decline for I→R transition
        lookback_years: Years of data for trend calculation
        classifications_: Dictionary of LSOA → LSOAClassification (set after fit)
    """

    growth_threshold_s_to_i: float = 0.10  # 10% annual growth to be "Infected"
    growth_threshold_i_to_r: float = 0.05  # <5% growth for "Recovered" after being I
    min_transactions: int = 3  # Minimum transactions to classify
    classifications_: dict[str, LSOAClassification] | None = field(
        default=None, init=False
    )
    lsoa_growth_stats_: pd.DataFrame | None = field(default=None, init=False)

    def fit(
        self,
        df: pd.DataFrame,
        predictions_df: pd.DataFrame | None = None,
    ) -> "SIRClassifier":
        """Fit the SIR classifier by computing growth rates per LSOA.

        Args:
            df: Transaction DataFrame with columns:
                - lsoa_code
                - price
                - date (or year)
            predictions_df: Optional DataFrame with predicted prices per LSOA
                for anomaly calculation

        Returns:
            Self for method chaining
        """
        logger.info("Fitting SIR classifier", n_samples=len(df))

        # Validate columns
        required = ["lsoa_code", "price"]
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")

        # Ensure we have year column
        if "year" not in df.columns:
            if "date" in df.columns:
                df = df.copy()
                df["year"] = pd.to_datetime(df["date"]).dt.year
            else:
                raise ValueError("Need 'year' or 'date' column")

        # Compute growth statistics per LSOA
        self.lsoa_growth_stats_ = self._compute_growth_stats(df)

        # Add anomaly scores if predictions provided
        if predictions_df is not None:
            self._add_anomaly_scores(predictions_df)
        else:
            self.lsoa_growth_stats_["anomaly_score"] = 0.0

        # Classify each LSOA
        self.classifications_ = {}
        for _, row in self.lsoa_growth_stats_.iterrows():
            classification = self._classify_lsoa(row)
            self.classifications_[classification.lsoa_code] = classification

        logger.info(
            "SIR classifier fitted",
            n_lsoas=len(self.classifications_),
            n_susceptible=sum(
                1 for c in self.classifications_.values()
                if c.compartment == Compartment.SUSCEPTIBLE
            ),
            n_infected=sum(
                1 for c in self.classifications_.values()
                if c.compartment == Compartment.INFECTED
            ),
            n_recovered=sum(
                1 for c in self.classifications_.values()
                if c.compartment == Compartment.RECOVERED
            ),
        )

        return self

    def _compute_growth_stats(self, df: pd.DataFrame) -> pd.DataFrame:
        """Compute price growth statistics per LSOA."""
        # Get min/max years
        years = sorted(df["year"].unique())
        max_year = max(years)

        # Group by LSOA and year
        yearly_stats = df.groupby(["lsoa_code", "year"]).agg(
            median_price=("price", "median"),
            count=("price", "count"),
        ).reset_index()

        # Pivot to get year columns
        pivoted = yearly_stats.pivot(
            index="lsoa_code",
            columns="year",
            values="median_price",
        ).reset_index()

        # Calculate growth rates
        result = pd.DataFrame({"lsoa_code": pivoted["lsoa_code"]})

        # 1-year growth
        if max_year in pivoted.columns and max_year - 1 in pivoted.columns:
            result["price_growth_1y"] = (
                (pivoted[max_year] - pivoted[max_year - 1]) / pivoted[max_year - 1]
            ).fillna(0)
        else:
            result["price_growth_1y"] = 0.0

        # 3-year growth (annualized)
        if max_year in pivoted.columns and max_year - 3 in pivoted.columns:
            total_growth = (
                (pivoted[max_year] - pivoted[max_year - 3]) / pivoted[max_year - 3]
            ).fillna(0)
            # Annualize: (1 + total)^(1/3) - 1
            result["price_growth_3y"] = np.power(1 + total_growth, 1/3) - 1
        else:
            result["price_growth_3y"] = result["price_growth_1y"]

        # Transaction count
        lsoa_counts = df.groupby("lsoa_code").size().reset_index(name="count")
        result = result.merge(lsoa_counts, on="lsoa_code", how="left")

        # Latest median price
        latest_prices = df[df["year"] == max_year].groupby("lsoa_code").agg(
            latest_price=("price", "median")
        ).reset_index()
        result = result.merge(latest_prices, on="lsoa_code", how="left")

        return result

    def _add_anomaly_scores(self, predictions_df: pd.DataFrame) -> None:
        """Add anomaly scores based on predicted vs actual prices."""
        if "lsoa_code" not in predictions_df.columns:
            return

        if "predicted_price" in predictions_df.columns:
            pred_col = "predicted_price"
        elif "predicted_price_median" in predictions_df.columns:
            pred_col = "predicted_price_median"
        else:
            self.lsoa_growth_stats_["anomaly_score"] = 0.0
            return

        # Merge predictions
        merged = self.lsoa_growth_stats_.merge(
            predictions_df[["lsoa_code", pred_col]],
            on="lsoa_code",
            how="left",
        )

        # Calculate anomaly as percentage deviation
        # Negative = actual < predicted (undervalued)
        if "latest_price" in merged.columns:
            merged["anomaly_score"] = (
                (merged["latest_price"] - merged[pred_col]) / merged[pred_col]
            ).fillna(0) * 100  # As percentage
        else:
            merged["anomaly_score"] = 0.0

        self.lsoa_growth_stats_["anomaly_score"] = merged["anomaly_score"]

    def _classify_lsoa(self, row: pd.Series) -> LSOAClassification:
        """Classify a single LSOA into S/I/R compartment."""
        lsoa_code = row["lsoa_code"]
        growth_1y = row.get("price_growth_1y", 0)
        growth_3y = row.get("price_growth_3y", 0)
        count = row.get("count", 0)
        anomaly = row.get("anomaly_score", 0)

        # Classification logic
        if count < self.min_transactions:
            # Low confidence: default to Susceptible
            compartment = Compartment.SUSCEPTIBLE
            transition_prob = 0.5  # Unknown
        elif growth_1y >= self.growth_threshold_s_to_i:
            # High current growth: Infected
            compartment = Compartment.INFECTED
            transition_prob = 0.0  # Already transitioned
        elif growth_3y >= self.growth_threshold_s_to_i and growth_1y < self.growth_threshold_i_to_r:
            # Was growing but slowed down: Recovered
            compartment = Compartment.RECOVERED
            transition_prob = 0.0  # Already peaked
        else:
            # Low growth: Susceptible
            compartment = Compartment.SUSCEPTIBLE
            # Higher transition probability if undervalued or slight growth
            base_prob = 0.1
            if anomaly < -10:  # Significantly undervalued
                base_prob += 0.2
            if 0 < growth_1y < self.growth_threshold_s_to_i:
                # Some growth but not Infected yet
                base_prob += growth_1y * 2  # More growth = higher probability
            transition_prob = min(0.9, base_prob)

        # Market heat (0-1 scale)
        # Combines growth rate and transaction activity
        heat_from_growth = min(1.0, max(0, growth_1y / 0.20))  # 20% growth = max heat
        market_heat = heat_from_growth

        return LSOAClassification(
            lsoa_code=lsoa_code,
            compartment=compartment,
            transition_prob=round(transition_prob, 2),
            price_growth_1y=round(growth_1y, 4),
            price_growth_3y=round(growth_3y, 4),
            market_heat=round(market_heat, 2),
            anomaly_score=round(anomaly, 2),
        )

    def get_classification(self, lsoa_code: str) -> LSOAClassification | None:
        """Get classification for a specific LSOA.

        Args:
            lsoa_code: LSOA code to look up

        Returns:
            LSOAClassification if found, None otherwise
        """
        if self.classifications_ is None:
            return None
        return self.classifications_.get(lsoa_code)

    def get_compartment(self, lsoa_code: str) -> str:
        """Get compartment string for an LSOA.

        Args:
            lsoa_code: LSOA code

        Returns:
            Compartment string ("S", "I", or "R"), or "S" if unknown
        """
        classification = self.get_classification(lsoa_code)
        if classification is None:
            return "S"  # Default to Susceptible
        return classification.compartment.value

    def get_transition_prob(self, lsoa_code: str) -> float:
        """Get S→I transition probability.

        Args:
            lsoa_code: LSOA code

        Returns:
            Transition probability (0-1), or 0.5 if unknown
        """
        classification = self.get_classification(lsoa_code)
        if classification is None:
            return 0.5
        return classification.transition_prob

    def get_market_heat(self, lsoa_code: str) -> float:
        """Get market heat metric.

        Args:
            lsoa_code: LSOA code

        Returns:
            Market heat (0-1), or 0.5 if unknown
        """
        classification = self.get_classification(lsoa_code)
        if classification is None:
            return 0.5
        return classification.market_heat

    def to_dataframe(self) -> pd.DataFrame:
        """Export all classifications as DataFrame.

        Returns:
            DataFrame with all LSOA classifications
        """
        if self.classifications_ is None:
            return pd.DataFrame()

        records = []
        for c in self.classifications_.values():
            records.append({
                "lsoa_code": c.lsoa_code,
                "compartment": c.compartment.value,
                "transition_prob": c.transition_prob,
                "price_growth_1y": c.price_growth_1y,
                "price_growth_3y": c.price_growth_3y,
                "market_heat": c.market_heat,
                "anomaly_score": c.anomaly_score,
            })

        return pd.DataFrame(records)

    def get_summary(self) -> dict[str, Any]:
        """Get summary statistics of classifications.

        Returns:
            Dictionary with compartment counts and averages
        """
        if self.classifications_ is None:
            return {}

        df = self.to_dataframe()
        return {
            "total_lsoas": len(df),
            "n_susceptible": len(df[df["compartment"] == "S"]),
            "n_infected": len(df[df["compartment"] == "I"]),
            "n_recovered": len(df[df["compartment"] == "R"]),
            "avg_market_heat": df["market_heat"].mean(),
            "avg_transition_prob_susceptible": df[df["compartment"] == "S"]["transition_prob"].mean(),
        }

    @property
    def is_fitted(self) -> bool:
        """Check if classifier has been fitted."""
        return self.classifications_ is not None
