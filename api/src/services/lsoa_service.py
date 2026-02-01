"""LSOA summary service for comprehensive market intelligence.

Provides complete LSOA data aggregation including predictions,
compartment classification, metrics, and investment signals.
"""

from typing import TYPE_CHECKING

from loguru import logger

from src.models.market import LsoaSummaryResponse
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError
from src.services.signal_service import generate_signal_reason
from src.services.validation import validate_lsoa_code, ValidationError
from src.spatial.queries import get_lsoa_full_summary

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Default values for invalid data
DEFAULT_COMPARTMENT = "R"
DEFAULT_SIGNAL = "FILTERED"
VALID_COMPARTMENTS = ("S", "I", "R")
VALID_SIGNALS = ("STRONG_BUY", "BUY", "HOLD", "AVOID", "SELL", "FILTERED")


class LsoaService:
    """Service for retrieving comprehensive LSOA summaries.

    Aggregates all LSOA data into a single response:
    - Prediction data (price, confidence interval, confidence)
    - SIR compartment classification
    - Market metrics (yield, anomaly score)
    - Investment signal with reason

    Data is pre-computed and stored in GeoParquet for fast retrieval.
    """

    def __init__(self, duckdb_client: "DuckDBClient | None") -> None:
        """Initialize the LSOA service.

        Args:
            duckdb_client: DuckDB client instance for querying data.
                          Can be None if service is unavailable.
        """
        self._client = duckdb_client

    def _ensure_available(self) -> None:
        """Check that the service dependencies are available.

        Raises:
            ServiceUnavailableError: If DuckDB client is not available.
        """
        if self._client is None:
            logger.error("LsoaService unavailable - DuckDB client is None")
            raise ServiceUnavailableError(
                "LsoaService",
                reason="DuckDB client not initialized",
            )

    def get_summary(self, lsoa_code: str) -> LsoaSummaryResponse:
        """Get comprehensive summary for an LSOA.

        Retrieves all prediction, classification, and signal data
        in a single query for optimal performance.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            LsoaSummaryResponse with all LSOA metrics.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up LSOA summary", lsoa_code=lsoa_code)

        result = get_lsoa_full_summary(self._client, lsoa_code)

        if len(result) == 0:
            logger.warning("LSOA not found for summary lookup", lsoa_code=lsoa_code)
            raise LsoaNotFoundError(lsoa_code)

        # Extract data
        row = result.iloc[0]
        predicted_price = float(row["predicted_price"])
        confidence_interval_lower = float(row["confidence_interval_lower"])
        confidence_interval_upper = float(row["confidence_interval_upper"])
        confidence = float(row["confidence"])
        compartment = str(row["compartment"])
        transition_prob = float(row["transition_prob"])
        yield_pct = float(row["yield_pct"])
        anomaly_score = float(row["anomaly_score"])
        signal = str(row["signal"])

        # Validate compartment
        if compartment not in VALID_COMPARTMENTS:
            logger.warning(
                "Invalid compartment in data, defaulting to R",
                lsoa_code=lsoa_code,
                compartment=compartment,
            )
            compartment = DEFAULT_COMPARTMENT

        # Validate signal
        if signal not in VALID_SIGNALS:
            logger.warning(
                "Invalid signal in data, defaulting to FILTERED",
                lsoa_code=lsoa_code,
                signal=signal,
            )
            signal = DEFAULT_SIGNAL

        # Generate signal reason using the shared function from signal_service
        signal_reason = generate_signal_reason(
            signal=signal,
            compartment=compartment,
            transition_prob=transition_prob,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
            confidence=confidence,
        )

        logger.info(
            "LSOA summary lookup successful",
            lsoa_code=lsoa_code,
            predicted_price=predicted_price,
            compartment=compartment,
            signal=signal,
        )

        return LsoaSummaryResponse(
            lsoa_code=lsoa_code,
            predicted_price=predicted_price,
            confidence_interval=(confidence_interval_lower, confidence_interval_upper),
            confidence=confidence,
            compartment=compartment,
            transition_prob=transition_prob,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
            signal=signal,
            signal_reason=signal_reason,
        )
