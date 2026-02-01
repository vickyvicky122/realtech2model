"""Tests for spatial features module."""

import pandas as pd
import pytest

from src.features.spatial import (
    create_spatial_features,
    _add_lsoa_aggregates,
    _add_district_features,
    get_spatial_feature_names,
)


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "lsoa_code": ["E01000001", "E01000001", "E01000001", "E01000002", "E01000002"],
        "district": ["Westminster", "Westminster", "Westminster", "Camden", "Camden"],
        "price": [500000, 520000, 480000, 400000, 420000],
    })


class TestCreateSpatialFeatures:
    """Tests for create_spatial_features function."""

    def test_creates_lsoa_aggregates(self, sample_df):
        """Should create LSOA aggregate features."""
        result = create_spatial_features(sample_df)

        assert "lsoa_median_price" in result.columns
        assert "lsoa_mean_price" in result.columns
        assert "lsoa_transaction_count" in result.columns

    def test_creates_district_features(self, sample_df):
        """Should create district features."""
        result = create_spatial_features(sample_df)

        assert "district_median_price" in result.columns
        assert "district_transaction_count" in result.columns
        assert "district_encoded" in result.columns

    def test_preserves_original_columns(self, sample_df):
        """Should preserve original columns."""
        result = create_spatial_features(sample_df)

        assert "lsoa_code" in result.columns
        assert "district" in result.columns
        assert "price" in result.columns


class TestAddLsoaAggregates:
    """Tests for _add_lsoa_aggregates function."""

    def test_calculates_transaction_count(self, sample_df):
        """Should calculate correct transaction counts."""
        result = _add_lsoa_aggregates(sample_df)

        # E01000001 has 3 transactions, E01000002 has 2
        assert result[result["lsoa_code"] == "E01000001"]["lsoa_transaction_count"].iloc[0] == 3
        assert result[result["lsoa_code"] == "E01000002"]["lsoa_transaction_count"].iloc[0] == 2

    def test_leave_one_out_mean(self, sample_df):
        """Should use leave-one-out for mean calculation."""
        result = _add_lsoa_aggregates(sample_df)

        # For the first record (price=500000) in E01000001,
        # leave-one-out mean = (520000 + 480000) / 2 = 500000
        first_record = result.iloc[0]
        expected_loo_mean = (520000 + 480000) / 2
        assert abs(first_record["lsoa_mean_price"] - expected_loo_mean) < 1

    def test_single_transaction_lsoa(self):
        """Should handle LSOAs with single transaction."""
        df = pd.DataFrame({
            "lsoa_code": ["E01000001", "E01000002"],
            "price": [500000, 400000],
        })

        result = _add_lsoa_aggregates(df)

        # Single transaction LSOAs should use overall mean
        overall_mean = df["price"].mean()
        for _, row in result.iterrows():
            # Leave-one-out with count=1 falls back to overall mean
            assert abs(row["lsoa_mean_price"] - overall_mean) < 1

    def test_creates_price_vs_median(self, sample_df):
        """Should create price_vs_lsoa_median ratio."""
        result = _add_lsoa_aggregates(sample_df)

        assert "price_vs_lsoa_median" in result.columns
        assert result["price_vs_lsoa_median"].notna().all()


class TestAddDistrictFeatures:
    """Tests for _add_district_features function."""

    def test_calculates_district_count(self, sample_df):
        """Should calculate district transaction counts."""
        result = _add_district_features(sample_df)

        westminster = result[result["district"] == "Westminster"]
        assert westminster["district_transaction_count"].iloc[0] == 3

    def test_alphabetical_encoding(self, sample_df):
        """Should encode districts alphabetically to avoid data leakage."""
        result = _add_district_features(sample_df)

        # Camden < Westminster alphabetically
        camden_code = result[result["district"] == "Camden"]["district_encoded"].iloc[0]
        westminster_code = result[result["district"] == "Westminster"]["district_encoded"].iloc[0]

        assert camden_code < westminster_code

    def test_custom_encoder(self, sample_df):
        """Should use custom encoder if provided."""
        custom_encoder = {"Westminster": 0, "Camden": 1}
        result = _add_district_features(sample_df, district_encoder=custom_encoder)

        westminster_code = result[result["district"] == "Westminster"]["district_encoded"].iloc[0]
        camden_code = result[result["district"] == "Camden"]["district_encoded"].iloc[0]

        assert westminster_code == 0
        assert camden_code == 1

    def test_unknown_district_gets_minus_one(self):
        """Should encode unknown districts as -1."""
        df = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "district": ["NewDistrict"],
            "price": [500000],
        })
        custom_encoder = {"Westminster": 0, "Camden": 1}

        result = _add_district_features(df, district_encoder=custom_encoder)

        assert result["district_encoded"].iloc[0] == -1


class TestGetSpatialFeatureNames:
    """Tests for get_spatial_feature_names function."""

    def test_returns_list(self):
        """Should return a list of strings."""
        names = get_spatial_feature_names()

        assert isinstance(names, list)
        assert all(isinstance(n, str) for n in names)

    def test_includes_key_features(self):
        """Should include key spatial columns."""
        names = get_spatial_feature_names()

        assert "lsoa_median_price" in names
        assert "lsoa_mean_price" in names
        assert "district_encoded" in names
