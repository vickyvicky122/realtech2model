"""Pydantic schemas for map tile data.

Provides GeoJSON-compliant response structures for the /map/tiles endpoint.
"""

from typing import Literal

from pydantic import BaseModel, Field

from src.models.market import Signal


class MapTileProperties(BaseModel):
    """Properties for a single LSOA in the map tile response.

    Contains lightweight data for map visualization without geometry.
    """

    lsoa_code: str = Field(
        ...,
        description="LSOA code identifier for client-side join with tileset",
        examples=["E01000001"],
    )
    market_heat: float = Field(
        ...,
        description="Market heat indicator from -100 (opportunity) to +100 (hot)",
        examples=[25.5],
    )
    predicted_price: float = Field(
        ...,
        description="Predicted property price in GBP",
        examples=[450000.0],
    )
    signal: Signal = Field(
        ...,
        description="Investment signal recommendation",
        examples=["HOLD"],
    )


class MapTileFeature(BaseModel):
    """GeoJSON Feature for a single LSOA.

    Geometry is null as boundaries are served via Mapbox vector tiles.
    """

    type: Literal["Feature"] = Field(
        default="Feature",
        description="GeoJSON feature type",
    )
    properties: MapTileProperties = Field(
        ...,
        description="LSOA properties for map visualization",
    )
    geometry: None = Field(
        default=None,
        description="Null - geometry served via Mapbox vector tiles",
    )


class MapTileResponse(BaseModel):
    """GeoJSON FeatureCollection containing all LSOA market heat data.

    Used by the frontend to color LSOA polygons based on market heat.
    Client-side joins this data with Mapbox vector tile geometry.
    """

    type: Literal["FeatureCollection"] = Field(
        default="FeatureCollection",
        description="GeoJSON collection type",
    )
    features: list[MapTileFeature] = Field(
        ...,
        description="List of LSOA features with market heat data",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {
                            "lsoa_code": "E01000001",
                            "market_heat": 25.5,
                            "predicted_price": 450000.0,
                            "signal": "HOLD",
                        },
                        "geometry": None,
                    },
                    {
                        "type": "Feature",
                        "properties": {
                            "lsoa_code": "E01000002",
                            "market_heat": -15.2,
                            "predicted_price": 380000.0,
                            "signal": "BUY",
                        },
                        "geometry": None,
                    },
                ],
            }
        }
    }
