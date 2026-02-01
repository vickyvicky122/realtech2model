"""London geographic boundary validation.

All coordinates use GeoJSON convention: [longitude, latitude]
"""

from typing import NamedTuple


class Bounds(NamedTuple):
    """Geographic bounding box with min/max coordinates."""

    min_lng: float
    min_lat: float
    max_lng: float
    max_lat: float


# London bounding box coordinates
# Covers Greater London area approximately
LONDON_BOUNDS = Bounds(
    min_lng=-0.51,  # West boundary
    max_lng=0.33,   # East boundary
    min_lat=51.28,  # South boundary
    max_lat=51.69,  # North boundary
)


def validate_london_bounds(lng: float, lat: float) -> bool:
    """Validate coordinates are within London bounds.

    Uses GeoJSON coordinate order: longitude first, latitude second.

    Args:
        lng: Longitude (x-coordinate), valid range: -0.51 to 0.33
        lat: Latitude (y-coordinate), valid range: 51.28 to 51.69

    Returns:
        True if coordinates are within London bounds, False otherwise.

    Examples:
        >>> validate_london_bounds(-0.1276, 51.5074)  # Central London
        True
        >>> validate_london_bounds(0.5, 51.5)  # East of London
        False
        >>> validate_london_bounds(51.5, -0.1)  # Wrong order - will fail
        False
    """
    return (
        LONDON_BOUNDS.min_lng <= lng <= LONDON_BOUNDS.max_lng
        and LONDON_BOUNDS.min_lat <= lat <= LONDON_BOUNDS.max_lat
    )


def get_london_center() -> tuple[float, float]:
    """Get the center point of the London bounding box.

    Returns:
        Tuple of (longitude, latitude) for the center of London bounds.
    """
    center_lng = (LONDON_BOUNDS.min_lng + LONDON_BOUNDS.max_lng) / 2
    center_lat = (LONDON_BOUNDS.min_lat + LONDON_BOUNDS.max_lat) / 2
    return (center_lng, center_lat)
