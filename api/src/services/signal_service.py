"""Investment signal generation service.

Generates actionable investment signals based on SIR compartment
classification, market metrics, and prediction confidence.
"""

from typing import TYPE_CHECKING

from loguru import logger

from src.models.market import Signal, SignalResponse
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError
from src.services.validation import validate_lsoa_code, ValidationError
from src.spatial.queries import get_lsoa_signal_data

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Signal generation thresholds
CONFIDENCE_THRESHOLD = 0.5
STRONG_BUY_TRANSITION_PROB = 0.3
STRONG_BUY_YIELD = 5.0
STRONG_BUY_ANOMALY = -10.0  # Undervaluation threshold
OVERVALUATION_THRESHOLD = 10.0


def generate_signal_reason(
    signal: Signal,
    compartment: str,
    transition_prob: float,
    yield_pct: float,
    anomaly_score: float,
    confidence: float,
) -> str:
    """Generate a human-readable reason for the signal.

    This is a module-level function so it can be reused by other services.

    Args:
        signal: The generated signal type.
        compartment: SIR compartment classification.
        transition_prob: S→I transition probability.
        yield_pct: Rental yield percentage.
        anomaly_score: Price deviation percentage.
        confidence: Prediction confidence score.

    Returns:
        Human-readable explanation of the signal.
    """
    if signal == "FILTERED":
        return f"Low prediction confidence ({confidence:.0%})"

    if signal == "STRONG_BUY":
        reasons = []
        if anomaly_score < STRONG_BUY_ANOMALY:
            reasons.append(f"Undervalued by {abs(anomaly_score):.1f}%")
        reasons.append(f"Susceptible with {transition_prob:.0%} transition probability")
        if yield_pct > STRONG_BUY_YIELD:
            reasons.append(f"{yield_pct:.1f}% yield")
        return ", ".join(reasons)

    if signal == "BUY":
        reasons = ["Susceptible area showing potential"]
        if anomaly_score < 0:
            reasons.append(f"slightly undervalued ({anomaly_score:.1f}%)")
        if transition_prob > 0.2:
            reasons.append(f"{transition_prob:.0%} transition probability")
        return ", ".join(reasons)

    if signal == "HOLD":
        return "Active growth phase (Infected) - hold for appreciation"

    if signal == "SELL":
        return f"Peaked market (Recovered) and overvalued by {anomaly_score:.1f}% - consider selling"

    if signal == "AVOID":
        return "Peaked market (Recovered) - limited upside potential"

    # Fallback for unexpected signal values
    return f"Investment signal: {signal}"


class SignalService:
    """Service for generating investment signals.

    Combines SIR compartment classification, market metrics (yield,
    anomaly score), and prediction confidence to generate actionable
    investment signals.

    Signal Types:
    - STRONG_BUY: Excellent opportunity (S + high metrics)
    - BUY: Good opportunity (S with favorable metrics)
    - HOLD: Keep position (I - active growth)
    - AVOID: Don't enter (R - peaked)
    - SELL: Exit position (R + overvalued)
    - FILTERED: Insufficient confidence
    """

    def __init__(self, duckdb_client: "DuckDBClient | None") -> None:
        """Initialize the signal service.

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
            logger.error("SignalService unavailable - DuckDB client is None")
            raise ServiceUnavailableError(
                "SignalService",
                reason="DuckDB client not initialized",
            )

    def get_signal(self, lsoa_code: str) -> SignalResponse:
        """Generate an investment signal for an LSOA.

        The signal is determined by:
        1. First checking if confidence is sufficient (>= 0.5)
        2. Then evaluating based on SIR compartment
        3. Finally considering metrics (yield, anomaly score)

        Args:
            lsoa_code: LSOA code to analyze (e.g., "E01000001").

        Returns:
            SignalResponse with signal type and explanation.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Generating investment signal", lsoa_code=lsoa_code)

        result = get_lsoa_signal_data(self._client, lsoa_code)

        if len(result) == 0:
            logger.warning("LSOA not found for signal generation", lsoa_code=lsoa_code)
            raise LsoaNotFoundError(lsoa_code)

        # Extract data
        compartment = str(result["compartment"].iloc[0])
        transition_prob = float(result["transition_prob"].iloc[0])
        yield_pct = float(result["yield_pct"].iloc[0])
        anomaly_score = float(result["anomaly_score"].iloc[0])
        confidence = float(result["confidence"].iloc[0])

        # Determine signal
        signal = self._determine_signal(
            compartment=compartment,
            transition_prob=transition_prob,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
            confidence=confidence,
        )

        # Generate reason using the shared function
        reason = generate_signal_reason(
            signal=signal,
            compartment=compartment,
            transition_prob=transition_prob,
            yield_pct=yield_pct,
            anomaly_score=anomaly_score,
            confidence=confidence,
        )

        logger.info(
            "Investment signal generated",
            lsoa_code=lsoa_code,
            signal=signal,
            compartment=compartment,
            confidence=confidence,
        )

        return SignalResponse(
            lsoa_code=lsoa_code,
            signal=signal,
            signal_reason=reason,
        )

    def _determine_signal(
        self,
        compartment: str,
        transition_prob: float,
        yield_pct: float,
        anomaly_score: float,
        confidence: float,
    ) -> Signal:
        """Determine the investment signal based on all factors.

        Decision logic:
        1. FILTERED if confidence < 0.5
        2. For S (Susceptible):
           - STRONG_BUY if all criteria met
           - BUY otherwise
        3. For I (Infected): HOLD
        4. For R (Recovered):
           - SELL if overvalued
           - AVOID otherwise

        Args:
            compartment: SIR compartment ("S", "I", "R").
            transition_prob: S→I transition probability.
            yield_pct: Rental yield percentage.
            anomaly_score: Price deviation percentage.
            confidence: Prediction confidence score.

        Returns:
            Investment signal type.
        """
        # Check confidence first
        if confidence < CONFIDENCE_THRESHOLD:
            return "FILTERED"

        # Susceptible compartment - potential opportunity
        if compartment == "S":
            # Check for STRONG_BUY criteria
            is_strong_buy = (
                transition_prob > STRONG_BUY_TRANSITION_PROB
                and yield_pct > STRONG_BUY_YIELD
                and anomaly_score < STRONG_BUY_ANOMALY
            )
            if is_strong_buy:
                return "STRONG_BUY"
            return "BUY"

        # Infected compartment - active growth
        if compartment == "I":
            return "HOLD"

        # Recovered compartment - peaked market
        if compartment == "R":
            if anomaly_score > OVERVALUATION_THRESHOLD:
                return "SELL"
            return "AVOID"

        # Default fallback for unexpected compartment values
        logger.warning(
            "Unexpected compartment value, defaulting to AVOID",
            compartment=compartment,
        )
        return "AVOID"
