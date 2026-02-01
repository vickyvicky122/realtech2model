"""CLI entry point for model validation pipeline.

Usage:
    validate-model --model model.pkl --data features.parquet

    Options:
        --model: Path to trained model file
        --data: Path to feature Parquet file
        --output: Path for validation report (JSON)
        --skip-cv: Skip cross-validation for faster validation
"""

import argparse
import sys
from pathlib import Path

from loguru import logger

from src.validation.validate import validate_model_file


def main() -> int:
    """Main entry point for validation CLI."""
    parser = argparse.ArgumentParser(
        description="Validate trained property valuation model",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--model",
        "-m",
        type=Path,
        required=True,
        help="Path to trained model file (.pkl)",
    )

    parser.add_argument(
        "--data",
        "-d",
        type=Path,
        required=True,
        help="Path to feature Parquet file",
    )

    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Path for validation report (JSON)",
    )

    parser.add_argument(
        "--skip-cv",
        action="store_true",
        help="Skip cross-validation for faster validation",
    )

    args = parser.parse_args()

    # Validate inputs
    if not args.model.exists():
        logger.error(f"Model file not found: {args.model}")
        return 1

    if not args.data.exists():
        logger.error(f"Data file not found: {args.data}")
        return 1

    # Run validation
    try:
        result = validate_model_file(
            model_path=args.model,
            data_path=args.data,
            output_path=args.output,
            skip_cv=args.skip_cv,
        )

        # Print summary
        print("\n" + "=" * 60)
        status = "PASSED" if result.passed else "FAILED"
        print(f"VALIDATION {status}")
        print("=" * 60)
        print(f"Version:       {result.version}")
        print()
        print("METRICS:")
        print(f"  MAE:         {result.mae:,.0f}")
        print(f"  RMSE:        {result.rmse:,.0f}")
        print(f"  R2:          {result.r2:.4f}")
        print(f"  MAPE:        {result.mape:.1f}%")
        print()
        print("THRESHOLD CHECKS:")
        print(f"  MAE < £50k:  {'PASS' if result.mae_passes else 'FAIL'}")
        print(f"  Baselines:   {'PASS' if result.baseline_passes else 'FAIL'}")
        print(f"  Coverage:    {'PASS' if result.coverage_passes else 'FAIL'} ({result.coverage*100:.1f}%)")
        print(f"  Spatial CV:  {'PASS' if result.spatial_cv_passes else 'FAIL'}")
        print(f"  Temporal CV: {'PASS' if result.temporal_cv_passes else 'FAIL'}")
        print()
        print("BASELINE IMPROVEMENTS:")
        for name, imp in result.baseline_improvements.items():
            status_str = "PASS" if imp >= 0.10 else "FAIL"
            print(f"  vs {name}: {imp*100:+.1f}% [{status_str}]")
        print()

        if result.failure_reasons:
            print("FAILURE REASONS:")
            for reason in result.failure_reasons:
                print(f"  - {reason}")
            print()

        print(f"Duration:      {result.duration_seconds:.1f}s")
        print("=" * 60)

        if args.output:
            print(f"\nReport saved to: {args.output}")

        return 0 if result.passed else 1

    except Exception as e:
        logger.exception(f"Validation failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
