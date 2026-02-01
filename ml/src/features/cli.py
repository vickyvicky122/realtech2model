"""CLI entry point for feature engineering pipeline."""

import argparse
import sys
from pathlib import Path

from loguru import logger

from src.features.pipeline import run_feature_pipeline


def setup_logging(verbose: bool = False) -> None:
    """Configure loguru logging."""
    logger.remove()
    level = "DEBUG" if verbose else "INFO"
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=level,
    )


def main() -> int:
    """Main entry point for feature engineering CLI."""
    parser = argparse.ArgumentParser(
        description="Run feature engineering pipeline on Land Registry data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process land registry data into features
  create-features --input data/raw/land_registry/land_registry_20241231.parquet

  # Custom output directory
  create-features --input data.parquet --output-dir ./my_features

  # Include all UK data (not just London)
  create-features --input data.parquet --no-filter-london

  # Use postcode lookup for accurate LSOA mapping
  create-features --input data.parquet --postcode-lookup data/onspd.parquet
        """,
    )

    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        required=True,
        help="Input Parquet file (from land_registry ingestion)",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=Path("data/processed/features"),
        help="Output directory for feature files (default: data/processed/features)",
    )
    parser.add_argument(
        "--postcode-lookup",
        type=Path,
        default=None,
        help="Path to postcode→LSOA lookup file (optional)",
    )
    parser.add_argument(
        "--no-filter-london",
        action="store_true",
        help="Don't filter to London postcodes only",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Validate input file exists
    if not args.input.exists():
        parser.error(f"Input file not found: {args.input}")

    setup_logging(args.verbose)

    logger.info(
        "Starting feature engineering pipeline",
        input=str(args.input),
        output_dir=str(args.output_dir),
        filter_london=not args.no_filter_london,
    )

    try:
        report = run_feature_pipeline(
            input_path=args.input,
            output_dir=args.output_dir,
            postcode_lookup_path=args.postcode_lookup,
            filter_london=not args.no_filter_london,
        )

        # Check for significant data loss
        if report.output_records < report.input_records * 0.5:
            logger.warning(
                "Significant data loss during processing",
                input=report.input_records,
                output=report.output_records,
                loss_pct=f"{(1 - report.output_records/report.input_records)*100:.1f}%",
            )

        logger.info(f"Features saved to: {report.output_file}")
        return 0

    except Exception as e:
        logger.error("Feature pipeline failed", error=str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
