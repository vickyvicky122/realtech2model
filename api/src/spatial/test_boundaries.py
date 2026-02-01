"""Tests for London boundary validation."""

import pytest
from src.spatial.boundaries import (
    validate_london_bounds,
    get_london_center,
    LONDON_BOUNDS,
)


class TestLondonBounds:
    """Test London boundary constants."""

    def test_bounds_is_named_tuple(self):
        """LONDON_BOUNDS should be a NamedTuple with expected fields."""
        assert hasattr(LONDON_BOUNDS, "min_lng")
        assert hasattr(LONDON_BOUNDS, "max_lng")
        assert hasattr(LONDON_BOUNDS, "min_lat")
        assert hasattr(LONDON_BOUNDS, "max_lat")

    def test_bounds_values_are_reasonable(self):
        """Bounds should cover Greater London area."""
        # Longitude: roughly -0.51 to 0.33
        assert LONDON_BOUNDS.min_lng < 0
        assert LONDON_BOUNDS.max_lng > 0
        assert LONDON_BOUNDS.min_lng < LONDON_BOUNDS.max_lng

        # Latitude: roughly 51.28 to 51.69
        assert LONDON_BOUNDS.min_lat > 51
        assert LONDON_BOUNDS.max_lat < 52
        assert LONDON_BOUNDS.min_lat < LONDON_BOUNDS.max_lat


class TestValidateLondonBounds:
    """Test coordinate validation function."""

    def test_central_london_valid(self):
        """Central London coordinates should be valid."""
        # Big Ben / Westminster
        assert validate_london_bounds(-0.1246, 51.5007) is True

    def test_city_of_london_valid(self):
        """City of London coordinates should be valid."""
        # Bank of England area
        assert validate_london_bounds(-0.0887, 51.5140) is True

    def test_canary_wharf_valid(self):
        """Canary Wharf (East London) should be valid."""
        assert validate_london_bounds(-0.0235, 51.5054) is True

    def test_heathrow_area_valid(self):
        """Heathrow area (West London) should be valid."""
        assert validate_london_bounds(-0.4543, 51.4700) is True

    def test_edge_valid_min_bounds(self):
        """Minimum boundary edge should be valid."""
        assert validate_london_bounds(-0.51, 51.28) is True

    def test_edge_valid_max_bounds(self):
        """Maximum boundary edge should be valid."""
        assert validate_london_bounds(0.33, 51.69) is True

    def test_outside_west(self):
        """Coordinates west of London should be invalid."""
        assert validate_london_bounds(-0.52, 51.5) is False

    def test_outside_east(self):
        """Coordinates east of London should be invalid."""
        assert validate_london_bounds(0.34, 51.5) is False

    def test_outside_south(self):
        """Coordinates south of London should be invalid."""
        assert validate_london_bounds(-0.1, 51.27) is False

    def test_outside_north(self):
        """Coordinates north of London should be invalid."""
        assert validate_london_bounds(-0.1, 51.70) is False

    def test_wrong_coordinate_order_detected(self):
        """Wrong coordinate order (lat, lng) should fail.

        If someone accidentally passes latitude as longitude,
        51.5 as longitude would be > 0.33 (outside bounds).
        """
        assert validate_london_bounds(51.5, -0.1) is False

    def test_completely_outside_europe(self):
        """New York coordinates should be invalid."""
        assert validate_london_bounds(-74.006, 40.7128) is False

    def test_zero_coordinates(self):
        """Origin coordinates should be invalid (in Gulf of Guinea)."""
        assert validate_london_bounds(0.0, 0.0) is False


class TestGetLondonCenter:
    """Test London center calculation."""

    def test_center_is_within_bounds(self):
        """Center point should be within London bounds."""
        center_lng, center_lat = get_london_center()
        assert validate_london_bounds(center_lng, center_lat) is True

    def test_center_is_roughly_correct(self):
        """Center should be approximately in central London area."""
        center_lng, center_lat = get_london_center()
        # Should be roughly around -0.09, 51.48
        assert -0.2 < center_lng < 0.0
        assert 51.4 < center_lat < 51.6

    def test_center_returns_tuple(self):
        """Center should return a tuple of two floats."""
        result = get_london_center()
        assert isinstance(result, tuple)
        assert len(result) == 2
        assert isinstance(result[0], float)
        assert isinstance(result[1], float)
