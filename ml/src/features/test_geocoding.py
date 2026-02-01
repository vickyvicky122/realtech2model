"""Tests for geocoding module."""

import pandas as pd
import pytest

from src.features.geocoding import (
    _stable_hash,
    normalize_postcode,
    is_london_postcode,
    add_lsoa_codes,
    filter_london_transactions,
    LONDON_POSTCODE_PREFIXES,
)


class TestStableHash:
    """Tests for _stable_hash function."""

    def test_returns_integer(self):
        """Should return an integer."""
        result = _stable_hash("test")
        assert isinstance(result, int)

    def test_deterministic(self):
        """Should return the same value for the same input."""
        result1 = _stable_hash("SW1A")
        result2 = _stable_hash("SW1A")
        assert result1 == result2

    def test_different_inputs_different_hashes(self):
        """Should return different values for different inputs."""
        result1 = _stable_hash("SW1A")
        result2 = _stable_hash("E1")
        assert result1 != result2


class TestNormalizePostcode:
    """Tests for normalize_postcode function."""

    def test_normalizes_valid_postcode(self):
        """Should normalize valid UK postcode."""
        assert normalize_postcode("sw1a 1aa") == "SW1A 1AA"
        assert normalize_postcode("E1  6AN") == "E1 6AN"
        assert normalize_postcode("n1 9gu") == "N1 9GU"

    def test_returns_none_for_invalid(self):
        """Should return None for invalid postcodes."""
        assert normalize_postcode("INVALID") is None
        assert normalize_postcode("12345") is None
        assert normalize_postcode("") is None

    def test_handles_none_input(self):
        """Should handle None input."""
        assert normalize_postcode(None) is None

    def test_handles_nan_input(self):
        """Should handle NaN input."""
        assert normalize_postcode(pd.NA) is None


class TestIsLondonPostcode:
    """Tests for is_london_postcode function."""

    def test_recognizes_london_postcodes(self):
        """Should recognize London postcodes."""
        assert is_london_postcode("SW1A 1AA") is True
        assert is_london_postcode("E1 6AN") is True
        assert is_london_postcode("N1 9GU") is True
        assert is_london_postcode("W1K 1AB") is True
        assert is_london_postcode("SE1 7PB") is True

    def test_rejects_non_london_postcodes(self):
        """Should reject non-London postcodes."""
        assert is_london_postcode("M1 1AA") is False  # Manchester
        assert is_london_postcode("B1 1AA") is False  # Birmingham
        assert is_london_postcode("LS1 1AA") is False  # Leeds

    def test_handles_none(self):
        """Should handle None input."""
        assert is_london_postcode(None) is False

    def test_recognizes_outer_london(self):
        """Should recognize outer London postcodes."""
        assert is_london_postcode("BR1 1AA") is True  # Bromley
        assert is_london_postcode("CR0 1AA") is True  # Croydon
        assert is_london_postcode("HA1 1AA") is True  # Harrow


class TestAddLsoaCodes:
    """Tests for add_lsoa_codes function."""

    @pytest.fixture
    def sample_df(self):
        """Create sample DataFrame for testing."""
        return pd.DataFrame({
            "postcode": ["SW1A 1AA", "E1 6AN", "N1 9GU", "INVALID"],
            "price": [500000, 400000, 350000, 300000],
        })

    def test_adds_lsoa_code_column(self, sample_df):
        """Should add lsoa_code column."""
        result = add_lsoa_codes(sample_df)
        assert "lsoa_code" in result.columns

    def test_adds_latitude_column(self, sample_df):
        """Should add latitude column."""
        result = add_lsoa_codes(sample_df)
        assert "latitude" in result.columns

    def test_adds_longitude_column(self, sample_df):
        """Should add longitude column."""
        result = add_lsoa_codes(sample_df)
        assert "longitude" in result.columns

    def test_placeholder_lsoa_format(self, sample_df):
        """Should generate LSOA codes in correct format."""
        result = add_lsoa_codes(sample_df)
        valid_lsoas = result["lsoa_code"].dropna()

        for lsoa in valid_lsoas:
            assert lsoa.startswith("E01")
            assert len(lsoa) == 9

    def test_deterministic_lsoa_generation(self, sample_df):
        """Should generate same LSOA codes for same postcodes."""
        result1 = add_lsoa_codes(sample_df)
        result2 = add_lsoa_codes(sample_df)

        pd.testing.assert_series_equal(
            result1["lsoa_code"],
            result2["lsoa_code"],
        )

    def test_preserves_original_columns(self, sample_df):
        """Should preserve original columns."""
        result = add_lsoa_codes(sample_df)
        assert "postcode" in result.columns
        assert "price" in result.columns


class TestFilterLondonTransactions:
    """Tests for filter_london_transactions function."""

    @pytest.fixture
    def mixed_df(self):
        """Create DataFrame with London and non-London postcodes."""
        return pd.DataFrame({
            "postcode": ["SW1A 1AA", "E1 6AN", "M1 1AA", "B1 1AA", "N1 9GU"],
            "price": [500000, 400000, 200000, 180000, 350000],
        })

    def test_filters_to_london_only(self, mixed_df):
        """Should keep only London postcodes."""
        result = filter_london_transactions(mixed_df)

        assert len(result) == 3  # SW1A, E1, N1
        assert all(is_london_postcode(normalize_postcode(p)) for p in result["postcode"])

    def test_removes_non_london(self, mixed_df):
        """Should remove non-London postcodes."""
        result = filter_london_transactions(mixed_df)

        assert "M1 1AA" not in result["postcode"].values
        assert "B1 1AA" not in result["postcode"].values

    def test_empty_result_for_no_london(self):
        """Should return empty DataFrame if no London postcodes."""
        df = pd.DataFrame({
            "postcode": ["M1 1AA", "B1 1AA"],
            "price": [200000, 180000],
        })
        result = filter_london_transactions(df)
        assert len(result) == 0

    def test_preserves_columns(self, mixed_df):
        """Should preserve all columns."""
        result = filter_london_transactions(mixed_df)
        assert "postcode" in result.columns
        assert "price" in result.columns
