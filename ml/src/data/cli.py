"""CLI entry point for Land Registry data ingestion."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from loguru import logger

from src.data.land_registry import ingest_land_registry_data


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
    """Main entry point for Land Registry ingestion CLI."""
    parser = argparse.ArgumentParser(
        description="Ingest Land Registry Price Paid data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download and process 2024 data
  ingest-land-registry --year 2024

  # Download 2023 data to custom directory
  ingest-land-registry --year 2023 --output-dir ./my_data

  # Keep the temporary CSV file
  ingest-land-registry --year 2024 --no-cleanup
        """,
    )

    parser.add_argument(
        "--year",
        type=int,
        required=True,
        help="Year to download (e.g., 2024)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/raw/land_registry"),
        help="Output directory for processed Parquet files (default: data/raw/land_registry)",
    )
    parser.add_argument(
        "--temp-dir",
        type=Path,
        default=None,
        help="Temporary directory for CSV download (default: system temp)",
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_true",
        help="Don't delete temporary CSV file after processing",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Validate year
    current_year = datetime.now().year
    if args.year < 1995 or args.year > current_year:
        parser.error(f"Year must be between 1995 and {current_year}")

    setup_logging(args.verbose)

    logger.info(
        "Starting Land Registry ingestion",
        year=args.year,
        output_dir=str(args.output_dir),
    )

    try:
        report = ingest_land_registry_data(
            year=args.year,
            output_dir=args.output_dir,
            temp_dir=args.temp_dir,
            cleanup=not args.no_cleanup,
        )

        if report.rejected_records > 0 and report.total_records > 0:
            rejection_pct = (report.rejected_records / report.total_records) * 100
            if rejection_pct > 10:
                logger.warning(
                    "High rejection rate",
                    rate=f"{rejection_pct:.1f}%",
                )

        return 0

    except Exception as e:
        logger.error("Ingestion failed", error=str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())
