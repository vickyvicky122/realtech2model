"""Market metrics service for yield and anomaly score calculations.

Provides access to pre-computed market metrics for LSOAs,
enabling quantitative investment assessment.
"""

from typing import TYPE_CHECKING

from loguru import logger

from src.models.market import MarketMetricsResponse
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError
from src.services.validation import validate_lsoa_code, ValidationError
from src.spatial.queries import get_lsoa_metrics

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Threshold for considering an LSOA as undervalued (percentage)
UNDERVALUATION_THRESHOLD = -10.0

# Yield sanity bounds (percentage)
MIN_YIELD_PCT = 0.0
MAX_YIELD_PCT = 20.0  # 20% yield is extremely high for London property


class MetricsService:
    """Service for accessing market metrics data.

    Provides yield estimates and anomaly scores for LSOAs:
    - Yield: Estimated rental yield as a percentage
    - Anomaly Score: Deviation between actual and predicted prices
      (negative = undervalued, positive = overvalued)

    Metrics are pre-computed by the ML pipeline and stored
    in GeoParquet files for fast retrieval.
    """

    def __init__(self, duckdb_client: "DuckDBClient | None") -> None:
        """Initialize the metrics service.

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
            logger.error("MetricsService unavailable - DuckDB client is None")
            raise ServiceUnavailableError(
                "MetricsService",
                reason="DuckDB client not initialized",
            )

    def _fetch_metrics_data(self, lsoa_code: str) -> tuple[float, float]:
        """Fetch and validate metrics data for an LSOA.

        Internal method that performs the actual data retrieval and validation.
        Used by all public methods to avoid code duplication.

        Args:
            lsoa_code: Validated LSOA code to look up.

        Returns:
            Tuple of (yield_pct, anomaly_score) with validated values.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
        """
        result = get_lsoa_metrics(self._client, lsoa_code)

        if len(result) == 0:
            logger.warning("LSOA not found for metrics lookup", lsoa_code=lsoa_code)
            raise LsoaNotFoundError(lsoa_code)

        yield_pct = float(result["yield_pct"].iloc[0])
        anomaly_score = float(result["anomaly_score"].iloc[0])

        # Sanity check on yield - log warning but don't reject
        if yield_pct < MIN_YIELD_PCT or yield_pct > MAX_YIELD_PCT:
            logger.warning(
                "Yield value outside expected bounds",
                lsoa_code=lsoa_code,
                yield_pct=yield_pct,
                min_bound=MIN_YIELD_PCT,
                max_bound=MAX_YIELD_PCT,
            )

        return yield_pct, anomaly_score

    def get_yield(self, lsoa_code: str) -> float:
        """Get the estimated rental yield for an LSOA.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            Rental yield as a percentage (e.g., 5.8 for 5.8%).

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up yield", lsoa_code=lsoa_code)

        yield_pct, _ = self._fetch_metrics_data(lsoa_code)

        logger.debug(
            "Yield lookup successful",
            lsoa_code=lsoa_code,
            yield_pct=yield_pct,
        )

        return yield_pct

    def get_anomaly_score(self, lsoa_code: str) -> float:
        """Get the anomaly score for an LSOA.

        The anomaly score measures the deviation between actual prices
        and model predictions:
        - Negative values indicate undervaluation (actual < predicted)
        - Positive values indicate overvaluation (actual > predicted)

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            Anomaly score as a percentage (e.g., -12.3 means 12.3% undervalued).

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up anomaly score", lsoa_code=lsoa_code)

        _, anomaly_score = self._fetch_metrics_data(lsoa_code)

        logger.debug(
            "Anomaly score lookup successful",
            lsoa_code=lsoa_code,
            anomaly_score=anomaly_score,
        )

        return anomaly_score

    def get_metrics(self, lsoa_code: str) -> MarketMetricsResponse:
        """Get complete market metrics for an LSOA.

        Combines yield and anomaly score into a single response.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            MarketMetricsResponse with yield_pct and anomaly_score.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up metrics", lsoa_code=lsoa_code)

        yield_pct, anomaly_score = self._fetch_metrics_data(lsoa_code)

        logger.debug(
            "Metrics lookup successful",
            lsoa_code=lsoa_code,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
        )

        return MarketMetricsResponse(
            lsoa_code=lsoa_code,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
        )

    def is_undervalued(self, lsoa_code: str, anomaly_score: float | None = None) -> bool:
        """Check if an LSOA is potentially undervalued.

        An LSOA is considered undervalued if its anomaly score
        is below the undervaluation threshold (-10% by default).

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").
            anomaly_score: Optional pre-fetched anomaly score to avoid
                          redundant database queries.

        Returns:
            True if the LSOA is potentially undervalued, False otherwise.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        if anomaly_score is None:
            anomaly_score = self.get_anomaly_score(lsoa_code)

        is_undervalued_result = anomaly_score < UNDERVALUATION_THRESHOLD

        logger.debug(
            "Undervaluation check",
            lsoa_code=lsoa_code,
            anomaly_score=anomaly_score,
            threshold=UNDERVALUATION_THRESHOLD,
            is_undervalued=is_undervalued_result,
        )

        return is_undervalued_result
