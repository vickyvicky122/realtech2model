"""Test data utilities for spatial module testing.

Provides functions to create mock GeoParquet data for tests.
"""

import pandas as pd
from pathlib import Path


def create_mock_lsoa_data() -> pd.DataFrame:
    """Create mock LSOA prediction data for testing.

    Returns:
        DataFrame with sample LSOA data matching the expected schema.
    """
    return pd.DataFrame({
        "lsoa_code": ["E01000001", "E01000002", "E01000003"],
        "predicted_price": [450000.0, 380000.0, 520000.0],
        "confidence_interval_lower": [405000.0, 342000.0, 468000.0],
        "confidence_interval_upper": [495000.0, 418000.0, 572000.0],
        "confidence": [0.82, 0.75, 0.88],
        "compartment": ["S", "I", "R"],
        "transition_prob": [0.35, 0.0, 0.0],
        "yield_pct": [5.8, 4.2, 3.5],
        "anomaly_score": [-12.3, 5.1, -2.8],
        "signal": ["STRONG_BUY", "HOLD", "AVOID"],
        # Simplified WKT geometry for testing (simple squares)
        "geometry_wkt": [
            "POLYGON((-0.13 51.50, -0.12 51.50, -0.12 51.51, -0.13 51.51, -0.13 51.50))",
            "POLYGON((-0.12 51.50, -0.11 51.50, -0.11 51.51, -0.12 51.51, -0.12 51.50))",
            "POLYGON((-0.11 51.50, -0.10 51.50, -0.10 51.51, -0.11 51.51, -0.11 51.50))",
        ],
    })


def save_test_parquet(output_path: str | Path) -> None:
    """Save mock LSOA data as a parquet file.

    Args:
        output_path: Path where to save the parquet file.
    """
    df = create_mock_lsoa_data()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, index=False)


if __name__ == "__main__":
    # Generate test data when run directly
    test_path = Path(__file__).parent.parent.parent / "data" / "predictions" / "test_lsoa_data.parquet"
    save_test_parquet(test_path)
    print(f"Test parquet saved to: {test_path}")
