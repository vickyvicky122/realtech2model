"""Pydantic schemas for prediction requests and responses."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


# Valid property types for London properties
PropertyType = Literal["detached", "semi-detached", "terraced", "flat"]


class PropertyFeatures(BaseModel):
    """Input features for property prediction.

    These features describe the property being valued.
    """

    property_type: PropertyType = Field(
        ...,
        description="Property type: detached, semi-detached, terraced, or flat",
        examples=["flat", "terraced"],
    )
    bedrooms: int = Field(
        ...,
        ge=0,
        le=10,
        description="Number of bedrooms",
        examples=[2, 3],
    )
    bathrooms: int = Field(
        ...,
        ge=0,
        le=10,
        description="Number of bathrooms",
        examples=[1, 2],
    )
    floor_area_sqm: Optional[float] = Field(
        None,
        ge=10,
        le=1000,
        description="Floor area in square meters",
        examples=[75.0, 120.0],
    )


class PredictionRequest(BaseModel):
    """Request body for /predict endpoint.

    Coordinates use GeoJSON convention: longitude first, latitude second.
    """

    lng: float = Field(
        ...,
        ge=-0.51,
        le=0.33,
        description="Longitude (x-coordinate), range: -0.51 to 0.33",
        examples=[-0.1276],
    )
    lat: float = Field(
        ...,
        ge=51.28,
        le=51.69,
        description="Latitude (y-coordinate), range: 51.28 to 51.69",
        examples=[51.5074],
    )
    features: PropertyFeatures = Field(
        ...,
        description="Property features for valuation",
    )


class PredictionResponse(BaseModel):
    """Response from /predict endpoint.

    Contains the property valuation with confidence metrics.
    """

    predicted_price: float = Field(
        ...,
        description="Predicted property price in GBP",
        examples=[450000.0],
    )
    confidence_interval: tuple[float, float] = Field(
        ...,
        description="80% confidence interval (lower, upper) in GBP",
        examples=[(405000.0, 495000.0)],
    )
    confidence: float = Field(
        ...,
        ge=0,
        le=1,
        description="Confidence score from 0 (low) to 1 (high)",
        examples=[0.82],
    )
    lsoa_code: Optional[str] = Field(
        None,
        description="LSOA code for the location",
        examples=["E01000001"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "predicted_price": 450000.0,
                    "confidence_interval": [405000.0, 495000.0],
                    "confidence": 0.82,
                    "lsoa_code": "E01000001",
                }
            ]
        }
    }


class PredictionError(BaseModel):
    """Error response for prediction failures."""

    error: str = Field(
        ...,
        description="Human-readable error message",
    )
    code: str = Field(
        ...,
        description="Machine-readable error code",
    )
    details: Optional[dict] = Field(
        None,
        description="Additional error details",
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "error": "Coordinates outside London",
                    "code": "INVALID_COORDINATES",
                    "details": {"lng": 0.5, "lat": 51.5},
                }
            ]
        }
    }
