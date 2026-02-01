"""Pydantic schemas for market intelligence data."""

from typing import Literal

from pydantic import BaseModel, Field


# SIR compartment type representing gentrification cycle stage
Compartment = Literal["S", "I", "R"]


class CompartmentResponse(BaseModel):
    """Response containing SIR compartment classification data.

    SIR Model:
    - S (Susceptible): Areas showing early gentrification indicators
    - I (Infected): Areas experiencing active rapid price growth
    - R (Recovered): Areas where growth has peaked and stabilized
    """

    lsoa_code: str = Field(
        ...,
        description="LSOA code identifier",
        examples=["E01000001"],
    )
    compartment: Compartment = Field(
        ...,
        description="SIR compartment classification: S (Susceptible), I (Infected), R (Recovered)",
        examples=["S"],
    )
    transition_prob: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="S→I transition probability (0.0 for I or R compartments)",
        examples=[0.35],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "lsoa_code": "E01000001",
                    "compartment": "S",
                    "transition_prob": 0.35,
                }
            ]
        }
    }


class MarketMetricsResponse(BaseModel):
    """Response containing market metrics for an LSOA."""

    lsoa_code: str = Field(
        ...,
        description="LSOA code identifier",
        examples=["E01000001"],
    )
    yield_pct: float = Field(
        ...,
        description="Estimated rental yield as percentage",
        examples=[5.8],
    )
    anomaly_score: float = Field(
        ...,
        description="Deviation between actual and predicted prices (negative = undervalued)",
        examples=[-12.3],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "lsoa_code": "E01000001",
                    "yield_pct": 5.8,
                    "anomaly_score": -12.3,
                }
            ]
        }
    }


# Investment signal types
Signal = Literal["STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED"]


class SignalResponse(BaseModel):
    """Response containing investment signal for an LSOA."""

    lsoa_code: str = Field(
        ...,
        description="LSOA code identifier",
        examples=["E01000001"],
    )
    signal: Signal = Field(
        ...,
        description="Investment signal recommendation",
        examples=["STRONG_BUY"],
    )
    signal_reason: str = Field(
        ...,
        description="Explanation for the investment signal",
        examples=["Undervalued by 12%, Susceptible with 35% transition probability"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "lsoa_code": "E01000001",
                    "signal": "STRONG_BUY",
                    "signal_reason": "Undervalued by 12%, Susceptible with 35% transition probability",
                }
            ]
        }
    }


class LsoaSummaryResponse(BaseModel):
    """Complete LSOA summary with all metrics and signals.

    Aggregates prediction, compartment, metrics, and signal data.
    """

    lsoa_code: str = Field(
        ...,
        description="LSOA code identifier",
        examples=["E01000001"],
    )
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
    compartment: Compartment = Field(
        ...,
        description="SIR compartment classification",
        examples=["S"],
    )
    transition_prob: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="S→I transition probability",
        examples=[0.35],
    )
    yield_pct: float = Field(
        ...,
        description="Estimated rental yield as percentage",
        examples=[5.8],
    )
    anomaly_score: float = Field(
        ...,
        description="Deviation between actual and predicted prices",
        examples=[-12.3],
    )
    signal: Signal = Field(
        ...,
        description="Investment signal recommendation",
        examples=["STRONG_BUY"],
    )
    signal_reason: str = Field(
        ...,
        description="Explanation for the investment signal",
        examples=["Undervalued by 12%, Susceptible with 35% transition probability"],
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "lsoa_code": "E01000001",
                    "predicted_price": 450000.0,
                    "confidence_interval": [405000.0, 495000.0],
                    "confidence": 0.82,
                    "compartment": "S",
                    "transition_prob": 0.35,
                    "yield_pct": 5.8,
                    "anomaly_score": -12.3,
                    "signal": "STRONG_BUY",
                    "signal_reason": "Undervalued by 12%, Susceptible with 35% transition probability",
                }
            ]
        }
    }
