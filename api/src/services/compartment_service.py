"""SIR Compartment classification service.

Provides access to pre-computed SIR compartment classifications
for LSOAs, identifying where areas are in the gentrification cycle.
"""

from typing import TYPE_CHECKING

from loguru import logger

from src.models.market import Compartment, CompartmentResponse
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError
from src.services.validation import validate_lsoa_code, ValidationError
from src.spatial.queries import get_lsoa_compartment

if TYPE_CHECKING:
    from src.spatial.duckdb_client import DuckDBClient


# Default compartment for invalid values
DEFAULT_COMPARTMENT: Compartment = "R"


class CompartmentService:
    """Service for accessing SIR compartment classifications.

    The SIR model classifies LSOAs into three compartments:
    - S (Susceptible): Areas showing early gentrification indicators
    - I (Infected): Areas experiencing active rapid price growth
    - R (Recovered): Areas where growth has peaked and stabilized

    Compartment data is pre-computed by the ML pipeline and stored
    in GeoParquet files for fast retrieval.
    """

    def __init__(self, duckdb_client: "DuckDBClient | None") -> None:
        """Initialize the compartment service.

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
            logger.error("CompartmentService unavailable - DuckDB client is None")
            raise ServiceUnavailableError(
                "CompartmentService",
                reason="DuckDB client not initialized",
            )

    def _fetch_compartment_data(self, lsoa_code: str) -> tuple[Compartment, float]:
        """Fetch and validate compartment data for an LSOA.

        Internal method that performs the actual data retrieval and validation.
        Used by all public methods to avoid code duplication.

        Args:
            lsoa_code: Validated LSOA code to look up.

        Returns:
            Tuple of (compartment, transition_prob) with validated values.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
        """
        result = get_lsoa_compartment(self._client, lsoa_code)

        if len(result) == 0:
            logger.warning("LSOA not found for compartment lookup", lsoa_code=lsoa_code)
            raise LsoaNotFoundError(lsoa_code)

        compartment = result["compartment"].iloc[0]
        transition_prob = float(result["transition_prob"].iloc[0])

        # Validate compartment value
        if compartment not in ("S", "I", "R"):
            logger.error(
                "Invalid compartment value in data",
                lsoa_code=lsoa_code,
                compartment=compartment,
            )
            compartment = DEFAULT_COMPARTMENT

        # For I and R compartments, transition probability should be 0
        if compartment in ("I", "R"):
            transition_prob = 0.0

        # Ensure probability is in valid range
        transition_prob = max(0.0, min(1.0, transition_prob))

        return compartment, transition_prob

    def get_compartment(self, lsoa_code: str) -> Compartment:
        """Get the SIR compartment classification for an LSOA.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            Compartment classification: "S", "I", or "R".

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up compartment", lsoa_code=lsoa_code)

        compartment, _ = self._fetch_compartment_data(lsoa_code)

        logger.debug(
            "Compartment lookup successful",
            lsoa_code=lsoa_code,
            compartment=compartment,
        )

        return compartment

    def get_transition_probability(self, lsoa_code: str) -> float:
        """Get the S→I transition probability for an LSOA.

        For LSOAs in the Susceptible compartment, returns the probability
        of transitioning to the Infected compartment (active gentrification).

        For LSOAs already in Infected or Recovered compartments, returns 0.0
        since they have already transitioned.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            Transition probability as a float between 0.0 and 1.0.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up transition probability", lsoa_code=lsoa_code)

        compartment, transition_prob = self._fetch_compartment_data(lsoa_code)

        logger.debug(
            "Transition probability lookup successful",
            lsoa_code=lsoa_code,
            compartment=compartment,
            transition_prob=transition_prob,
        )

        return transition_prob

    def get_compartment_data(self, lsoa_code: str) -> CompartmentResponse:
        """Get complete compartment data for an LSOA.

        Combines compartment classification and transition probability
        into a single response.

        Args:
            lsoa_code: LSOA code to look up (e.g., "E01000001").

        Returns:
            CompartmentResponse with compartment and transition probability.

        Raises:
            LsoaNotFoundError: If the LSOA code is not found.
            ServiceUnavailableError: If DuckDB client is unavailable.
            ValidationError: If the LSOA code format is invalid.
        """
        self._ensure_available()
        lsoa_code = validate_lsoa_code(lsoa_code)

        logger.debug("Looking up compartment data", lsoa_code=lsoa_code)

        compartment, transition_prob = self._fetch_compartment_data(lsoa_code)

        logger.debug(
            "Compartment data lookup successful",
            lsoa_code=lsoa_code,
            compartment=compartment,
            transition_prob=transition_prob,
        )

        return CompartmentResponse(
            lsoa_code=lsoa_code,
            compartment=compartment,
            transition_prob=transition_prob,
        )
