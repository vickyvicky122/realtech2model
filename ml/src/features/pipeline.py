"""Feature engineering pipeline orchestrator.

Coordinates all feature engineering steps into a single pipeline.
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd
from loguru import logger

from src.features.geocoding import add_lsoa_codes, filter_london_transactions
from src.features.hedonic import create_hedonic_features
from src.features.spatial import create_spatial_features
from src.features.temporal import create_temporal_features, create_price_trends


@dataclass
class FeaturePipelineReport:
    """Report of feature engineering pipeline results."""

    input_records: int = 0
    output_records: int = 0
    london_filtered: int = 0
    features_created: int = 0
    input_file: str = ""
    output_file: str = ""
    duration_seconds: float = 0.0
    feature_columns: list[str] = field(default_factory=list)

    def log_summary(self) -> None:
        """Log a summary of the pipeline report."""
        logger.info(
            "Feature pipeline complete",
            input=self.input_records,
            output=self.output_records,
            london_filtered=self.london_filtered,
            features=self.features_created,
            duration_s=round(self.duration_seconds, 2),
        )


def run_feature_pipeline(
    input_path: Path | str,
    output_dir: Path | str,
    postcode_lookup_path: Path | str | None = None,
    filter_london: bool = True,
) -> FeaturePipelineReport:
    """Run the complete feature engineering pipeline.

    Pipeline steps:
    1. Load raw transaction data
    2. Filter to London (optional)
    3. Add LSOA codes via geocoding
    4. Create hedonic features
    5. Create temporal features
    6. Create spatial features
    7. Save to Parquet

    Args:
        input_path: Path to input Parquet file (from land_registry ingestion)
        output_dir: Directory to save output features
        postcode_lookup_path: Optional path to postcode→LSOA lookup file
        filter_london: Whether to filter to London postcodes only

    Returns:
        FeaturePipelineReport with processing statistics
    """
    start_time = time.time()
    report = FeaturePipelineReport()

    input_path = Path(input_path)
    output_dir = Path(output_dir)
    report.input_file = str(input_path)

    # Step 1: Load data
    logger.info("Loading input data", path=str(input_path))
    df = pd.read_parquet(input_path)
    report.input_records = len(df)
    logger.info(f"Loaded {len(df)} records")

    # Step 2: Filter to London (optional)
    if filter_london:
        df = filter_london_transactions(df)
        report.london_filtered = report.input_records - len(df)

    # Step 3: Add LSOA codes
    df = add_lsoa_codes(df, postcode_lookup_path)

    # Remove records without LSOA codes
    before_lsoa = len(df)
    df = df[df["lsoa_code"].notna()].copy()
    if len(df) < before_lsoa:
        logger.warning(
            "Removed records without LSOA",
            removed=before_lsoa - len(df),
        )

    # Step 4: Create hedonic features
    df = create_hedonic_features(df)

    # Step 5: Create temporal features
    df = create_temporal_features(df)

    # Step 6: Create spatial features
    df = create_spatial_features(df)

    # Step 7: Create price trends (after spatial features for LSOA grouping)
    if "lsoa_code" in df.columns and len(df) > 0:
        df = create_price_trends(df, group_col="lsoa_code", windows=[30, 90])

    # Prepare output
    report.output_records = len(df)
    report.feature_columns = df.columns.tolist()
    report.features_created = len([c for c in df.columns if c not in [
        "transaction_id", "price", "date", "postcode", "address",
        "town", "district", "county", "property_type", "tenure", "new_build",
    ]])

    # Save output
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d")
    output_path = output_dir / f"features_{timestamp}.parquet"
    df.to_parquet(output_path, index=False)
    report.output_file = str(output_path)

    report.duration_seconds = time.time() - start_time
    report.log_summary()

    return report


def get_feature_columns() -> list[str]:
    """Get list of all feature columns created by the pipeline.

    Returns:
        List of feature column names
    """
    from src.features.hedonic import get_hedonic_feature_names
    from src.features.temporal import get_temporal_feature_names
    from src.features.spatial import get_spatial_feature_names

    return [
        # Identifiers (not features, but kept for reference)
        "transaction_id",
        "lsoa_code",
        "date",
        "latitude",
        "longitude",

        # Target
        "price",

        # Features
        *get_hedonic_feature_names(),
        *get_temporal_feature_names(),
        *get_spatial_feature_names(),
    ]
