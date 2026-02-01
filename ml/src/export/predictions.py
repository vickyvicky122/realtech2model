"""LSOA prediction generation for production export.

Generates predictions and investment signals for all London LSOAs.
"""

from dataclasses import dataclass
from typing import Any

import pandas as pd
from loguru import logger


# Investment signal types
SIGNALS = ["STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"]


@dataclass
class InvestmentSignal:
    """Investment signal with reasoning."""

    signal: str
    reason: str


def compute_investment_signal(
    compartment: str,
    transition_prob: float,
    anomaly_score: float,
    confidence: float,
    yield_pct: float = 5.0,  # Default yield for MVP
) -> InvestmentSignal:
    """Compute investment signal based on market metrics.

    Signal logic:
    - STRONG_BUY: Susceptible + high transition prob + undervalued
    - BUY: Susceptible with growth potential
    - HOLD: Infected (mid-cycle) or stable Susceptible
    - AVOID: Recovered (peaked)
    - SELL: Recovered + overvalued
    - FILTERED: Low confidence

    Args:
        compartment: SIR compartment ("S", "I", "R")
        transition_prob: Probability of S→I transition
        anomaly_score: Price deviation (negative = undervalued)
        confidence: Prediction confidence (0-1)
        yield_pct: Estimated rental yield

    Returns:
        InvestmentSignal with signal type and reason
    """
    # Low confidence filter
    if confidence < 0.5:
        return InvestmentSignal(
            signal="FILTERED",
            reason="Low prediction confidence",
        )

    # Susceptible: potential growth opportunity
    if compartment == "S":
        if transition_prob > 0.3 and anomaly_score < -10:
            return InvestmentSignal(
                signal="STRONG_BUY",
                reason=f"Undervalued by {abs(anomaly_score):.0f}%, "
                       f"{transition_prob*100:.0f}% transition probability",
            )
        elif transition_prob > 0.2 or anomaly_score < -5:
            reasons = []
            if transition_prob > 0.2:
                reasons.append(f"{transition_prob*100:.0f}% transition probability")
            if anomaly_score < -5:
                reasons.append(f"undervalued by {abs(anomaly_score):.0f}%")
            return InvestmentSignal(
                signal="BUY",
                reason=f"Susceptible area: {', '.join(reasons)}",
            )
        else:
            return InvestmentSignal(
                signal="HOLD",
                reason="Stable area, monitor for changes",
            )

    # Infected: currently in growth phase
    elif compartment == "I":
        if anomaly_score > 15:
            return InvestmentSignal(
                signal="HOLD",
                reason=f"Growth phase active but prices elevated by {anomaly_score:.0f}%",
            )
        else:
            return InvestmentSignal(
                signal="HOLD",
                reason="Currently in growth phase",
            )

    # Recovered: growth complete
    else:  # R
        if anomaly_score > 10:
            return InvestmentSignal(
                signal="SELL",
                reason=f"Overvalued by {anomaly_score:.0f}%, growth phase complete",
            )
        else:
            return InvestmentSignal(
                signal="AVOID",
                reason="Growth phase complete, limited upside",
            )


def generate_lsoa_predictions(
    model,  # EnsembleModel
    sir_df: pd.DataFrame,
    feature_df: pd.DataFrame,
) -> pd.DataFrame:
    """Generate predictions for all LSOAs with investment signals.

    Args:
        model: Fitted EnsembleModel
        sir_df: SIR classifications DataFrame with columns:
            lsoa_code, compartment, transition_prob, market_heat, anomaly_score
        feature_df: Feature DataFrame for getting unique LSOAs

    Returns:
        DataFrame with all prediction columns for API consumption
    """
    logger.info("Generating LSOA predictions")

    # Get unique LSOAs from features
    lsoa_codes = feature_df["lsoa_code"].unique()
    logger.info(f"Processing {len(lsoa_codes)} LSOAs")

    # Index SIR data by LSOA
    sir_dict = sir_df.set_index("lsoa_code").to_dict("index")

    records = []
    for lsoa_code in lsoa_codes:
        # Get model prediction for LSOA
        summary = model.predict_lsoa_summary(lsoa_code)
        if summary is None:
            continue

        # Get SIR classification
        sir_data = sir_dict.get(lsoa_code, {})
        compartment = sir_data.get("compartment", "S")
        transition_prob = sir_data.get("transition_prob", 0.0)
        market_heat = sir_data.get("market_heat", 0.5)
        anomaly_score = sir_data.get("anomaly_score", 0.0)
        price_growth_1y = sir_data.get("price_growth_1y", 0.0)

        # Compute investment signal
        signal = compute_investment_signal(
            compartment=compartment,
            transition_prob=transition_prob,
            anomaly_score=anomaly_score,
            confidence=summary["confidence"],
        )

        # Build record
        records.append({
            "lsoa_code": lsoa_code,
            "predicted_price": summary["predicted_price"],
            "confidence_interval_lower": summary["confidence_interval"][0],
            "confidence_interval_upper": summary["confidence_interval"][1],
            "confidence": summary["confidence"],
            "compartment": compartment,
            "transition_prob": transition_prob,
            "yield_pct": 5.0,  # Placeholder for MVP
            "anomaly_score": anomaly_score,
            "market_heat": market_heat,
            "price_growth_1y": price_growth_1y,
            "signal": signal.signal,
            "signal_reason": signal.reason,
            "sample_count": summary["sample_count"],
        })

    df = pd.DataFrame(records)

    # Log signal distribution
    signal_counts = df["signal"].value_counts().to_dict()
    logger.info(f"Signal distribution: {signal_counts}")

    return df


def export_to_parquet(
    df: pd.DataFrame,
    output_path: str,
) -> None:
    """Export predictions DataFrame to Parquet.

    Args:
        df: Predictions DataFrame
        output_path: Output file path
    """
    from pathlib import Path

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    df.to_parquet(path, index=False)
    logger.info(f"Exported {len(df)} predictions to {path}")
