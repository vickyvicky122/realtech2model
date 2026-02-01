"""Tests for temporal features module."""

import pandas as pd
import pytest

from src.features.temporal import (
    create_temporal_features,
    create_price_trends,
    get_temporal_feature_names,
)


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2024-01-15",  # Monday
            "2024-06-20",  # Thursday
            "2024-12-25",  # Wednesday
            "2024-03-16",  # Saturday
        ]),
        "price": [250000, 350000, 450000, 550000],
    })


class TestCreateTemporalFeatures:
    """Tests for create_temporal_features function."""

    def test_creates_year_column(self, sample_df):
        """Should extract year from date."""
        result = create_temporal_features(sample_df)

        assert "year" in result.columns
        assert result.iloc[0]["year"] == 2024

    def test_creates_month_column(self, sample_df):
        """Should extract month from date."""
        result = create_temporal_features(sample_df)

        assert "month" in result.columns
        assert result.iloc[0]["month"] == 1  # January
        assert result.iloc[1]["month"] == 6  # June

    def test_creates_quarter_column(self, sample_df):
        """Should extract quarter from date."""
        result = create_temporal_features(sample_df)

        assert "quarter" in result.columns
        assert result.iloc[0]["quarter"] == 1  # Q1
        assert result.iloc[1]["quarter"] == 2  # Q2

    def test_creates_day_of_week(self, sample_df):
        """Should create day of week column."""
        result = create_temporal_features(sample_df)

        assert "day_of_week" in result.columns
        assert result.iloc[0]["day_of_week"] == 0  # Monday
        assert result.iloc[3]["day_of_week"] == 5  # Saturday

    def test_creates_is_weekend(self, sample_df):
        """Should identify weekend transactions."""
        result = create_temporal_features(sample_df)

        assert "is_weekend" in result.columns
        assert result.iloc[0]["is_weekend"] == 0  # Monday
        assert result.iloc[3]["is_weekend"] == 1  # Saturday

    def test_creates_days_since_2000(self, sample_df):
        """Should calculate days since epoch."""
        result = create_temporal_features(sample_df)

        assert "days_since_2000" in result.columns
        assert result.iloc[0]["days_since_2000"] > 8000  # > 8000 days since 2000

    def test_handles_string_dates(self):
        """Should convert string dates to datetime."""
        df = pd.DataFrame({
            "date": ["2024-01-15", "2024-06-20"],
            "price": [250000, 350000],
        })

        result = create_temporal_features(df)

        assert "year" in result.columns
        assert result.iloc[0]["year"] == 2024

    def test_preserves_original_columns(self, sample_df):
        """Should preserve all original columns."""
        result = create_temporal_features(sample_df)

        assert "date" in result.columns
        assert "price" in result.columns


class TestGetTemporalFeatureNames:
    """Tests for get_temporal_feature_names function."""

    def test_returns_list(self):
        """Should return a list of strings."""
        names = get_temporal_feature_names()

        assert isinstance(names, list)
        assert all(isinstance(n, str) for n in names)

    def test_includes_key_features(self):
        """Should include key temporal columns."""
        names = get_temporal_feature_names()

        assert "year" in names
        assert "month" in names
        assert "quarter" in names
        assert "is_weekend" in names


class TestCreatePriceTrends:
    """Tests for create_price_trends function."""

    @pytest.fixture
    def price_df(self):
        """Create sample DataFrame with dates and groups."""
        return pd.DataFrame({
            "date": pd.to_datetime([
                "2024-01-01", "2024-01-15", "2024-02-01",
                "2024-01-05", "2024-01-20", "2024-02-10",
            ]),
            "price": [100000, 110000, 120000, 200000, 210000, 220000],
            "lsoa_code": ["E01000001", "E01000001", "E01000001", "E01000002", "E01000002", "E01000002"],
        })

    def test_creates_trend_columns(self, price_df):
        """Should create price trend columns."""
        result = create_price_trends(price_df, windows=[30, 90])

        assert "price_trend_30d" in result.columns
        assert "price_trend_90d" in result.columns

    def test_groups_by_lsoa(self, price_df):
        """Should calculate trends within LSOA groups."""
        result = create_price_trends(price_df, windows=[30])

        # Each LSOA should have its own rolling mean
        lsoa1 = result[result["lsoa_code"] == "E01000001"]["price_trend_30d"]
        lsoa2 = result[result["lsoa_code"] == "E01000002"]["price_trend_30d"]

        # Values should be different due to different price levels
        assert not lsoa1.equals(lsoa2)

    def test_handles_missing_group_column(self):
        """Should skip if group column doesn't exist."""
        df = pd.DataFrame({
            "date": pd.to_datetime(["2024-01-01", "2024-01-15"]),
            "price": [100000, 110000],
        })

        result = create_price_trends(df, group_col="nonexistent")

        # Should not raise, should return original
        assert "price_trend_30d" not in result.columns

    def test_default_windows(self, price_df):
        """Should use default windows [30, 90, 365] if not specified."""
        result = create_price_trends(price_df)

        assert "price_trend_30d" in result.columns
        assert "price_trend_90d" in result.columns
        assert "price_trend_365d" in result.columns

    def test_fills_nan_with_group_median(self, price_df):
        """Should fill NaN values with group median."""
        result = create_price_trends(price_df, windows=[30])

        # Should not have NaN values
        assert result["price_trend_30d"].notna().all()

    def test_preserves_original_columns(self, price_df):
        """Should preserve original columns."""
        result = create_price_trends(price_df, windows=[30])

        assert "date" in result.columns
        assert "price" in result.columns
        assert "lsoa_code" in result.columns
