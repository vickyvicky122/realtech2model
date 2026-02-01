"""Tests for feature pipeline module."""

import pandas as pd
import pytest

from src.features.pipeline import (
    run_feature_pipeline,
    get_feature_columns,
    FeaturePipelineReport,
)


@pytest.fixture
def sample_parquet(tmp_path):
    """Create sample parquet file for testing."""
    df = pd.DataFrame({
        "transaction_id": [f"txn_{i}" for i in range(10)],
        "price": [250000 + i * 10000 for i in range(10)],
        "date": pd.to_datetime(["2024-01-15"] * 10),
        "postcode": [
            "SW1A 1AA", "E1 6AN", "N1 9GU", "W1K 1AB", "SE1 7PB",
            "SW1A 2AA", "E1 7AN", "N1 8GU", "W1K 2AB", "M1 1AA",  # Last one is Manchester
        ],
        "property_type": ["F", "D", "S", "T", "F", "D", "S", "T", "F", "D"],
        "new_build": [True, False, False, True, False, True, False, True, False, True],
        "tenure": ["F", "L", "F", "L", "F", "L", "F", "L", "F", "L"],
        "address": ["10 Test Street"] * 10,
        "town": ["LONDON"] * 10,
        "district": ["WESTMINSTER", "TOWER HAMLETS", "ISLINGTON", "WESTMINSTER", "SOUTHWARK"] * 2,
        "county": ["GREATER LONDON"] * 10,
    })

    parquet_path = tmp_path / "test_data.parquet"
    df.to_parquet(parquet_path, index=False)
    return parquet_path


class TestRunFeaturePipeline:
    """Tests for run_feature_pipeline function."""

    def test_loads_and_processes_data(self, sample_parquet, tmp_path):
        """Should load parquet and create features."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(sample_parquet, output_dir)

        assert report.input_records == 10
        assert report.output_records > 0
        assert report.output_file != ""

    def test_filters_london_by_default(self, sample_parquet, tmp_path):
        """Should filter to London postcodes by default."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(sample_parquet, output_dir)

        # M1 1AA (Manchester) should be filtered out
        assert report.london_filtered > 0

    def test_skip_london_filter(self, sample_parquet, tmp_path):
        """Should skip London filter if requested."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(
            sample_parquet, output_dir, filter_london=False
        )

        assert report.london_filtered == 0

    def test_creates_output_file(self, sample_parquet, tmp_path):
        """Should create output parquet file."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(sample_parquet, output_dir)

        from pathlib import Path
        assert Path(report.output_file).exists()

    def test_creates_feature_columns(self, sample_parquet, tmp_path):
        """Should create feature columns."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(sample_parquet, output_dir)

        assert report.features_created > 0
        assert len(report.feature_columns) > 10

    def test_output_readable(self, sample_parquet, tmp_path):
        """Should create readable output file."""
        output_dir = tmp_path / "output"

        report = run_feature_pipeline(sample_parquet, output_dir)

        df = pd.read_parquet(report.output_file)
        assert len(df) == report.output_records


class TestFeaturePipelineReport:
    """Tests for FeaturePipelineReport dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        report = FeaturePipelineReport()

        assert report.input_records == 0
        assert report.output_records == 0
        assert report.feature_columns == []

    def test_log_summary_does_not_raise(self):
        """Should log summary without errors."""
        report = FeaturePipelineReport(
            input_records=100,
            output_records=90,
            features_created=15,
        )

        # Should not raise
        report.log_summary()


class TestGetFeatureColumns:
    """Tests for get_feature_columns function."""

    def test_returns_list(self):
        """Should return a list of strings."""
        columns = get_feature_columns()

        assert isinstance(columns, list)
        assert all(isinstance(c, str) for c in columns)

    def test_includes_identifiers(self):
        """Should include identifier columns."""
        columns = get_feature_columns()

        assert "transaction_id" in columns
        assert "lsoa_code" in columns

    def test_includes_target(self):
        """Should include target column."""
        columns = get_feature_columns()

        assert "price" in columns

    def test_includes_features(self):
        """Should include feature columns."""
        columns = get_feature_columns()

        # From hedonic
        assert "bedrooms" in columns or any("property" in c for c in columns)
        # From temporal
        assert "year" in columns
        # From spatial
        assert "lsoa_median_price" in columns
