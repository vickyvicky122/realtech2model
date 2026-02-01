"""Training pipeline orchestrator for property valuation models.

Coordinates the full training pipeline:
1. Load feature data
2. Split into train/eval sets
3. Train XGBoost and spatial models
4. Create ensemble
5. Classify LSOAs into SIR compartments
6. Save all outputs
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from loguru import logger
from sklearn.model_selection import train_test_split

from src.models.ensemble import EnsembleModel
from src.models.sir import SIRClassifier


@dataclass
class TrainingReport:
    """Report of training pipeline results."""

    version: str = ""
    input_records: int = 0
    train_records: int = 0
    eval_records: int = 0
    n_features: int = 0
    n_lsoas: int = 0

    # Model metrics
    train_mae: float = 0.0
    train_rmse: float = 0.0
    train_r2: float = 0.0
    eval_mae: float = 0.0
    eval_rmse: float = 0.0
    eval_r2: float = 0.0

    # SIR stats
    n_susceptible: int = 0
    n_infected: int = 0
    n_recovered: int = 0

    # Output paths
    model_path: str = ""
    sir_path: str = ""
    predictions_path: str = ""

    duration_seconds: float = 0.0

    def log_summary(self) -> None:
        """Log training summary."""
        logger.info(
            "Training pipeline complete",
            version=self.version,
            train_mae=round(self.train_mae, 4),
            eval_mae=round(self.eval_mae, 4),
            train_r2=round(self.train_r2, 4),
            eval_r2=round(self.eval_r2, 4),
            n_lsoas=self.n_lsoas,
            duration_s=round(self.duration_seconds, 2),
        )

    def to_dict(self) -> dict[str, Any]:
        """Convert report to dictionary."""
        return {
            "version": self.version,
            "input_records": self.input_records,
            "train_records": self.train_records,
            "eval_records": self.eval_records,
            "n_features": self.n_features,
            "n_lsoas": self.n_lsoas,
            "train_mae": self.train_mae,
            "train_rmse": self.train_rmse,
            "train_r2": self.train_r2,
            "eval_mae": self.eval_mae,
            "eval_rmse": self.eval_rmse,
            "eval_r2": self.eval_r2,
            "n_susceptible": self.n_susceptible,
            "n_infected": self.n_infected,
            "n_recovered": self.n_recovered,
            "model_path": self.model_path,
            "sir_path": self.sir_path,
            "predictions_path": self.predictions_path,
            "duration_seconds": self.duration_seconds,
        }


def run_training_pipeline(
    input_path: Path | str,
    output_dir: Path | str,
    version_tag: str | None = None,
    eval_split: float = 0.2,
    random_state: int = 42,
) -> TrainingReport:
    """Run the complete model training pipeline.

    Pipeline steps:
    1. Load feature data from Parquet
    2. Split into train/eval sets (temporal if date available)
    3. Train ensemble model (XGBoost + spatial)
    4. Evaluate on holdout set
    5. Fit SIR classifier for market dynamics
    6. Generate LSOA-level predictions
    7. Save all outputs

    Args:
        input_path: Path to feature Parquet file (from feature pipeline)
        output_dir: Directory for output files
        version_tag: Optional version tag (default: auto-generated from date)
        eval_split: Fraction of data for evaluation (default: 0.2)
        random_state: Random seed for reproducibility

    Returns:
        TrainingReport with training statistics and output paths
    """
    start_time = time.time()
    report = TrainingReport()

    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate version tag
    if version_tag is None:
        version_tag = f"v1_{datetime.now().strftime('%Y%m%d')}"
    report.version = version_tag

    logger.info(
        "Starting training pipeline",
        version=version_tag,
        input=str(input_path),
        output_dir=str(output_dir),
    )

    # Step 1: Load data
    logger.info("Loading feature data")
    df = pd.read_parquet(input_path)
    report.input_records = len(df)
    logger.info(f"Loaded {len(df)} records")

    # Step 2: Split data
    logger.info("Splitting train/eval sets")
    train_df, eval_df = _split_data(df, eval_split, random_state)
    report.train_records = len(train_df)
    report.eval_records = len(eval_df)
    logger.info(f"Train: {len(train_df)}, Eval: {len(eval_df)}")

    # Step 3: Train ensemble model
    logger.info("Training ensemble model")
    ensemble = EnsembleModel(version=version_tag)
    ensemble.fit(train_df, eval_df)
    report.n_features = len(ensemble.feature_columns)

    # Step 4: Evaluate on holdout
    logger.info("Evaluating on holdout set")
    eval_metrics = _evaluate_model(ensemble, eval_df)
    train_metrics = ensemble.train_metrics_ or {}

    report.train_mae = train_metrics.get("mae", 0)
    report.train_rmse = train_metrics.get("rmse", 0)
    report.train_r2 = train_metrics.get("r2", 0)
    report.eval_mae = eval_metrics["mae"]
    report.eval_rmse = eval_metrics["rmse"]
    report.eval_r2 = eval_metrics["r2"]

    # Step 5: Fit SIR classifier
    logger.info("Fitting SIR classifier")
    sir = SIRClassifier()
    sir.fit(df)  # Use full dataset for SIR

    sir_summary = sir.get_summary()
    report.n_susceptible = sir_summary.get("n_susceptible", 0)
    report.n_infected = sir_summary.get("n_infected", 0)
    report.n_recovered = sir_summary.get("n_recovered", 0)
    report.n_lsoas = sir_summary.get("total_lsoas", 0)

    # Step 6: Generate LSOA predictions
    logger.info("Generating LSOA predictions")
    lsoa_predictions = _generate_lsoa_predictions(ensemble, sir, df)

    # Step 7: Save outputs
    logger.info("Saving outputs")

    # Save ensemble model
    model_path = output_dir / f"ensemble_{version_tag}.pkl"
    ensemble.save(model_path)
    report.model_path = str(model_path)

    # Save SIR classifications
    sir_path = output_dir / f"sir_{version_tag}.parquet"
    sir.to_dataframe().to_parquet(sir_path, index=False)
    report.sir_path = str(sir_path)

    # Save LSOA predictions
    predictions_path = output_dir / f"predictions_{version_tag}.parquet"
    lsoa_predictions.to_parquet(predictions_path, index=False)
    report.predictions_path = str(predictions_path)

    report.duration_seconds = time.time() - start_time
    report.log_summary()

    return report


def _split_data(
    df: pd.DataFrame,
    eval_split: float,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split data into train and eval sets.

    Uses temporal split if date column available, otherwise random split.
    """
    if "date" in df.columns or "year" in df.columns:
        # Temporal split: use most recent data for eval
        if "year" in df.columns:
            years = sorted(df["year"].unique())
            if len(years) >= 2:
                cutoff_year = years[-1]  # Most recent year for eval
                train_df = df[df["year"] < cutoff_year].copy()
                eval_df = df[df["year"] >= cutoff_year].copy()
                logger.info(
                    "Temporal split",
                    train_years=years[:-1],
                    eval_year=cutoff_year,
                )
                return train_df, eval_df

    # Fallback: random split
    train_df, eval_df = train_test_split(
        df,
        test_size=eval_split,
        random_state=random_state,
    )
    return train_df, eval_df


def _evaluate_model(
    model: EnsembleModel,
    df: pd.DataFrame,
) -> dict[str, float]:
    """Evaluate model on a dataset."""
    predictions = model.predict(df)
    actuals = df["log_price"].values

    residuals = actuals - predictions
    mae = np.mean(np.abs(residuals))
    rmse = np.sqrt(np.mean(residuals ** 2))
    r2 = 1 - np.var(residuals) / np.var(actuals) if np.var(actuals) > 0 else 0

    return {
        "mae": mae,
        "rmse": rmse,
        "r2": r2,
        "n_samples": len(df),
    }


def _generate_lsoa_predictions(
    ensemble: EnsembleModel,
    sir: SIRClassifier,
    df: pd.DataFrame,
) -> pd.DataFrame:
    """Generate LSOA-level predictions with all metrics.

    Returns DataFrame with:
    - lsoa_code
    - predicted_price
    - confidence_interval_lower/upper
    - confidence
    - compartment
    - transition_prob
    - market_heat
    - anomaly_score
    """
    # Get unique LSOAs
    lsoa_codes = df["lsoa_code"].unique()

    records = []
    for lsoa_code in lsoa_codes:
        # Get ensemble prediction
        summary = ensemble.predict_lsoa_summary(lsoa_code)
        if summary is None:
            continue

        # Get SIR classification
        classification = sir.get_classification(lsoa_code)
        if classification is None:
            compartment = "S"
            transition_prob = 0.5
            market_heat = 0.5
            anomaly_score = 0.0
            price_growth_1y = 0.0
        else:
            compartment = classification.compartment.value
            transition_prob = classification.transition_prob
            market_heat = classification.market_heat
            anomaly_score = classification.anomaly_score
            price_growth_1y = classification.price_growth_1y

        records.append({
            "lsoa_code": lsoa_code,
            "predicted_price": summary["predicted_price"],
            "confidence_interval_lower": summary["confidence_interval"][0],
            "confidence_interval_upper": summary["confidence_interval"][1],
            "confidence": summary["confidence"],
            "compartment": compartment,
            "transition_prob": transition_prob,
            "market_heat": market_heat,
            "anomaly_score": anomaly_score,
            "price_growth_1y": price_growth_1y,
            "sample_count": summary["sample_count"],
        })

    return pd.DataFrame(records)


def load_trained_model(model_path: Path | str, validate: bool = True) -> EnsembleModel:
    """Load a trained ensemble model with validation.

    Args:
        model_path: Path to model pickle file
        validate: Whether to validate model structure after loading

    Returns:
        Loaded EnsembleModel

    Raises:
        ValueError: If model file is invalid
        FileNotFoundError: If model file doesn't exist
    """
    model_path = Path(model_path)
    logger.info("Loading trained model", path=str(model_path))

    model = EnsembleModel.load(model_path, validate=validate)

    logger.info(
        "Model loaded successfully",
        version=model.version,
        n_features=len(model.feature_columns),
    )

    return model
