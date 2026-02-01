"""CLI entry point for model deployment pipeline.

Usage:
    deploy-model --model outputs/ensemble_v1.pkl --sir outputs/sir_v1.parquet \\
                 --data features.parquet --api-dir ../api/data

    Options:
        --model: Path to trained ensemble model
        --sir: Path to SIR classifications Parquet
        --data: Path to feature Parquet file
        --api-dir: API data directory (api/data/)
        --output-dir: Directory for export files
        --skip-validation: Skip validation step
        --no-archive: Don't archive old production files
"""

import argparse
import sys
from pathlib import Path

from loguru import logger

from src.export.deploy import run_deployment_pipeline
from src.export.promote import verify_deployment


def main() -> int:
    """Main entry point for deployment CLI."""
    parser = argparse.ArgumentParser(
        description="Deploy trained model and predictions to production",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--model",
        "-m",
        type=Path,
        required=True,
        help="Path to trained ensemble model (.pkl)",
    )

    parser.add_argument(
        "--sir",
        "-s",
        type=Path,
        required=True,
        help="Path to SIR classifications Parquet",
    )

    parser.add_argument(
        "--data",
        "-d",
        type=Path,
        required=True,
        help="Path to feature Parquet file",
    )

    parser.add_argument(
        "--api-dir",
        "-a",
        type=Path,
        required=True,
        help="API data directory (api/data/)",
    )

    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=Path("outputs"),
        help="Directory for export files",
    )

    parser.add_argument(
        "--version",
        "-v",
        type=str,
        default=None,
        help="Version tag (default: from model)",
    )

    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip validation step",
    )

    parser.add_argument(
        "--no-archive",
        action="store_true",
        help="Don't archive old production files",
    )

    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Only verify current deployment status",
    )

    args = parser.parse_args()

    # Verify-only mode
    if args.verify_only:
        result = verify_deployment(args.api_dir)
        print("\n" + "=" * 60)
        print("DEPLOYMENT STATUS")
        print("=" * 60)
        print(f"Ready:            {'YES' if result['ready'] else 'NO'}")
        print(f"Models dir:       {'OK' if result['models_dir_exists'] else 'MISSING'}")
        print(f"Predictions dir:  {'OK' if result['predictions_dir_exists'] else 'MISSING'}")
        if result['model_file']:
            print(f"Model file:       {result['model_file']}")
            print(f"Model size:       {result.get('model_size_mb', 'N/A')} MB")
        if result['predictions_file']:
            print(f"Predictions file: {result['predictions_file']}")
            print(f"N predictions:    {result.get('n_predictions', 'N/A')}")
        print("=" * 60)
        return 0 if result['ready'] else 1

    # Validate inputs
    if not args.model.exists():
        logger.error(f"Model file not found: {args.model}")
        return 1

    if not args.sir.exists():
        logger.error(f"SIR file not found: {args.sir}")
        return 1

    if not args.data.exists():
        logger.error(f"Data file not found: {args.data}")
        return 1

    # Run deployment
    try:
        result = run_deployment_pipeline(
            model_path=args.model,
            sir_path=args.sir,
            feature_path=args.data,
            output_dir=args.output_dir,
            api_data_dir=args.api_dir,
            version=args.version,
            skip_validation=args.skip_validation,
            archive_old=not args.no_archive,
        )

        # Print summary
        print("\n" + "=" * 60)
        status = "SUCCESS" if result.success else "FAILED"
        print(f"DEPLOYMENT {status}")
        print("=" * 60)
        print(f"Version:          {result.version}")
        print(f"LSOAs processed:  {result.n_lsoas:,}")
        print(f"Predictions:      {result.n_predictions:,}")
        print()
        print("FILES:")
        print(f"  Model:          {result.model_path}")
        print(f"  Predictions:    {result.predictions_path}")
        print()
        print("PRODUCTION:")
        print(f"  API model:      {result.api_model_path or 'N/A'}")
        print(f"  API predictions:{result.api_predictions_path or 'N/A'}")
        print()

        if result.errors:
            print("ERRORS:")
            for error in result.errors:
                print(f"  - {error}")
            print()

        print(f"Duration:         {result.duration_seconds:.1f}s")
        print("=" * 60)

        return 0 if result.success else 1

    except Exception as e:
        logger.exception(f"Deployment failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
