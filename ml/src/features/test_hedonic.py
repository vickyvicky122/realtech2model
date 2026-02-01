"""Tests for hedonic features module."""

import numpy as np
import pandas as pd
import pytest

from src.features.hedonic import (
    PROPERTY_TYPES,
    create_hedonic_features,
    get_hedonic_feature_names,
)


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "price": [250000, 350000, 450000, 550000],
        "property_type": ["D", "S", "T", "F"],
        "tenure": ["F", "L", "F", "L"],
        "new_build": [False, True, False, True],
    })


class TestCreateHedonicFeatures:
    """Tests for create_hedonic_features function."""

    def test_creates_property_type_columns(self, sample_df):
        """Should create one-hot encoded property type columns."""
        result = create_hedonic_features(sample_df)

        for ptype in PROPERTY_TYPES:
            col = f"property_type_{ptype}"
            assert col in result.columns

    def test_property_type_encoding_is_correct(self, sample_df):
        """Should correctly encode property types."""
        result = create_hedonic_features(sample_df)

        # First row is Detached
        assert result.iloc[0]["property_type_D"] == 1
        assert result.iloc[0]["property_type_S"] == 0

        # Second row is Semi-detached
        assert result.iloc[1]["property_type_S"] == 1
        assert result.iloc[1]["property_type_D"] == 0

    def test_creates_freehold_column(self, sample_df):
        """Should create is_freehold column."""
        result = create_hedonic_features(sample_df)

        assert "is_freehold" in result.columns
        assert result.iloc[0]["is_freehold"] == 1  # F = Freehold
        assert result.iloc[1]["is_freehold"] == 0  # L = Leasehold

    def test_creates_new_build_column(self, sample_df):
        """Should create is_new_build column."""
        result = create_hedonic_features(sample_df)

        assert "is_new_build" in result.columns
        assert result.iloc[0]["is_new_build"] == 0  # False
        assert result.iloc[1]["is_new_build"] == 1  # True

    def test_creates_log_price(self, sample_df):
        """Should create log-transformed price column."""
        result = create_hedonic_features(sample_df)

        assert "log_price" in result.columns
        assert np.isclose(result.iloc[0]["log_price"], np.log1p(250000))

    def test_handles_missing_new_build(self):
        """Should handle missing new_build values."""
        df = pd.DataFrame({
            "price": [250000],
            "property_type": ["D"],
            "tenure": ["F"],
            "new_build": [None],
        })

        result = create_hedonic_features(df)

        assert result.iloc[0]["is_new_build"] == 0  # None -> False -> 0

    def test_preserves_original_columns(self, sample_df):
        """Should preserve all original columns."""
        result = create_hedonic_features(sample_df)

        assert "price" in result.columns
        assert "property_type" in result.columns
        assert "tenure" in result.columns


class TestGetHedonicFeatureNames:
    """Tests for get_hedonic_feature_names function."""

    def test_returns_list(self):
        """Should return a list of strings."""
        names = get_hedonic_feature_names()

        assert isinstance(names, list)
        assert all(isinstance(n, str) for n in names)

    def test_includes_property_type_columns(self):
        """Should include property type columns."""
        names = get_hedonic_feature_names()

        for ptype in PROPERTY_TYPES:
            assert f"property_type_{ptype}" in names

    def test_includes_key_features(self):
        """Should include key feature columns."""
        names = get_hedonic_feature_names()

        assert "is_freehold" in names
        assert "is_new_build" in names
        assert "log_price" in names
