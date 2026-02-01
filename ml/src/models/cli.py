"""CLI entry point for model training pipeline.

Usage:
    train-model --input features.parquet --output-dir outputs/

    Options:
        --input: Path to feature Parquet file
        --output-dir: Directory for output files (models, predictions, SIR)
        --version: Optional version tag (default: auto-generated)
        --eval-split: Fraction of data for evaluation (default: 0.2)
"""

import argparse
import sys
from pathlib import Path

from loguru import logger

from src.models.train import run_training_pipeline


def main() -> int:
    """Main entry point for model training CLI."""
    parser = argparse.ArgumentParser(
        description="Train property valuation ensemble model",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        required=True,
        help="Path to feature Parquet file (from feature pipeline)",
    )

    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        required=True,
        help="Directory for output files (model, predictions, SIR)",
    )

    parser.add_argument(
        "--version",
        "-v",
        type=str,
        default=None,
        help="Version tag for output files (default: auto-generated)",
    )

    parser.add_argument(
        "--eval-split",
        type=float,
        default=0.2,
        help="Fraction of data for evaluation holdout",
    )

    parser.add_argument(
        "--random-seed",
        type=int,
        default=42,
        help="Random seed for reproducibility",
    )

    args = parser.parse_args()

    # Validate input file
    if not args.input.exists():
        logger.error(f"Input file not found: {args.input}")
        return 1

    # Run training pipeline
    try:
        report = run_training_pipeline(
            input_path=args.input,
            output_dir=args.output_dir,
            version_tag=args.version,
            eval_split=args.eval_split,
            random_state=args.random_seed,
        )

        # Print summary
        print("\n" + "=" * 60)
        print("TRAINING COMPLETE")
        print("=" * 60)
        print(f"Version:        {report.version}")
        print(f"Input records:  {report.input_records:,}")
        print(f"Train records:  {report.train_records:,}")
        print(f"Eval records:   {report.eval_records:,}")
        print(f"N features:     {report.n_features}")
        print(f"N LSOAs:        {report.n_lsoas}")
        print()
        print("MODEL METRICS:")
        print(f"  Train MAE:    {report.train_mae:.4f}")
        print(f"  Train R2:     {report.train_r2:.4f}")
        print(f"  Eval MAE:     {report.eval_mae:.4f}")
        print(f"  Eval R2:      {report.eval_r2:.4f}")
        print()
        print("SIR COMPARTMENTS:")
        print(f"  Susceptible:  {report.n_susceptible}")
        print(f"  Infected:     {report.n_infected}")
        print(f"  Recovered:    {report.n_recovered}")
        print()
        print("OUTPUT FILES:")
        print(f"  Model:        {report.model_path}")
        print(f"  SIR:          {report.sir_path}")
        print(f"  Predictions:  {report.predictions_path}")
        print()
        print(f"Duration:       {report.duration_seconds:.1f}s")
        print("=" * 60)

        return 0

    except Exception as e:
        logger.exception(f"Training failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
