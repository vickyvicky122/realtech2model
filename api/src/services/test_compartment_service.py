"""Tests for SIR Compartment classification service."""

import time
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.models.market import CompartmentResponse
from src.services.compartment_service import CompartmentService
from src.services.exceptions import LsoaNotFoundError, ServiceUnavailableError


@pytest.fixture
def mock_duckdb_client():
    """Create a mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def compartment_service(mock_duckdb_client):
    """Create a CompartmentService with mock client."""
    return CompartmentService(mock_duckdb_client)


@pytest.fixture
def susceptible_lsoa_data():
    """Create mock data for a Susceptible LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000001"],
        "compartment": ["S"],
        "transition_prob": [0.35],
    })


@pytest.fixture
def infected_lsoa_data():
    """Create mock data for an Infected LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000002"],
        "compartment": ["I"],
        "transition_prob": [0.0],
    })


@pytest.fixture
def recovered_lsoa_data():
    """Create mock data for a Recovered LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000003"],
        "compartment": ["R"],
        "transition_prob": [0.0],
    })


@pytest.fixture
def empty_data():
    """Create empty DataFrame for not found case."""
    return pd.DataFrame()


class TestGetCompartment:
    """Tests for get_compartment method."""

    def test_returns_susceptible_compartment(
        self, compartment_service, susceptible_lsoa_data
    ):
        """Should return 'S' for Susceptible LSOA."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            result = compartment_service.get_compartment("E01000001")

        assert result == "S"

    def test_returns_infected_compartment(
        self, compartment_service, infected_lsoa_data
    ):
        """Should return 'I' for Infected LSOA."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=infected_lsoa_data,
        ):
            result = compartment_service.get_compartment("E01000002")

        assert result == "I"

    def test_returns_recovered_compartment(
        self, compartment_service, recovered_lsoa_data
    ):
        """Should return 'R' for Recovered LSOA."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=recovered_lsoa_data,
        ):
            result = compartment_service.get_compartment("E01000003")

        assert result == "R"

    def test_raises_lsoa_not_found_for_invalid_code(
        self, compartment_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code (AC5)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError) as exc_info:
                compartment_service.get_compartment("INVALID")

        assert exc_info.value.lsoa_code == "INVALID"

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None (AC6)."""
        service = CompartmentService(None)

        with pytest.raises(ServiceUnavailableError) as exc_info:
            service.get_compartment("E01000001")

        assert exc_info.value.service_name == "CompartmentService"

    def test_handles_invalid_compartment_value(self, compartment_service):
        """Should default to 'R' for invalid compartment values."""
        invalid_data = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "compartment": ["X"],  # Invalid
            "transition_prob": [0.5],
        })

        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=invalid_data,
        ):
            result = compartment_service.get_compartment("E01000001")

        assert result == "R"


class TestGetTransitionProbability:
    """Tests for get_transition_probability method."""

    def test_returns_probability_for_susceptible(
        self, compartment_service, susceptible_lsoa_data
    ):
        """Should return transition probability for Susceptible LSOA (AC2)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            result = compartment_service.get_transition_probability("E01000001")

        assert result == 0.35
        assert 0.0 <= result <= 1.0

    def test_returns_zero_for_infected(self, compartment_service, infected_lsoa_data):
        """Should return 0.0 for Infected LSOA (AC3)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=infected_lsoa_data,
        ):
            result = compartment_service.get_transition_probability("E01000002")

        assert result == 0.0

    def test_returns_zero_for_recovered(
        self, compartment_service, recovered_lsoa_data
    ):
        """Should return 0.0 for Recovered LSOA (AC3)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=recovered_lsoa_data,
        ):
            result = compartment_service.get_transition_probability("E01000003")

        assert result == 0.0

    def test_forces_zero_for_infected_even_if_data_has_value(
        self, compartment_service
    ):
        """Should force 0.0 for Infected even if data has non-zero value."""
        data_with_incorrect_prob = pd.DataFrame({
            "lsoa_code": ["E01000002"],
            "compartment": ["I"],
            "transition_prob": [0.5],  # Should be 0 for Infected
        })

        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=data_with_incorrect_prob,
        ):
            result = compartment_service.get_transition_probability("E01000002")

        assert result == 0.0

    def test_clamps_probability_to_valid_range(self, compartment_service):
        """Should clamp probability to 0.0-1.0 range."""
        data_with_invalid_prob = pd.DataFrame({
            "lsoa_code": ["E01000001"],
            "compartment": ["S"],
            "transition_prob": [1.5],  # Invalid, > 1.0
        })

        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=data_with_invalid_prob,
        ):
            result = compartment_service.get_transition_probability("E01000001")

        assert result == 1.0

    def test_raises_lsoa_not_found_for_invalid_code(
        self, compartment_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError):
                compartment_service.get_transition_probability("INVALID")

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = CompartmentService(None)

        with pytest.raises(ServiceUnavailableError):
            service.get_transition_probability("E01000001")


class TestGetCompartmentData:
    """Tests for get_compartment_data method."""

    def test_returns_compartment_response(
        self, compartment_service, susceptible_lsoa_data
    ):
        """Should return CompartmentResponse with all fields."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            result = compartment_service.get_compartment_data("E01000001")

        assert isinstance(result, CompartmentResponse)
        assert result.lsoa_code == "E01000001"
        assert result.compartment == "S"
        assert result.transition_prob == 0.35

    def test_returns_zero_transition_prob_for_infected(
        self, compartment_service, infected_lsoa_data
    ):
        """Should return 0.0 transition_prob for Infected LSOA."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=infected_lsoa_data,
        ):
            result = compartment_service.get_compartment_data("E01000002")

        assert result.compartment == "I"
        assert result.transition_prob == 0.0

    def test_raises_lsoa_not_found_for_invalid_code(
        self, compartment_service, empty_data
    ):
        """Should raise LsoaNotFoundError for unknown LSOA code."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=empty_data,
        ):
            with pytest.raises(LsoaNotFoundError):
                compartment_service.get_compartment_data("INVALID")

    def test_raises_service_unavailable_when_client_none(self):
        """Should raise ServiceUnavailableError when DuckDB client is None."""
        service = CompartmentService(None)

        with pytest.raises(ServiceUnavailableError):
            service.get_compartment_data("E01000001")


class TestPerformance:
    """Tests for performance requirements."""

    def test_compartment_lookup_under_100ms(self, compartment_service, susceptible_lsoa_data):
        """Compartment lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            start = time.time()
            compartment_service.get_compartment("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_transition_probability_under_100ms(
        self, compartment_service, susceptible_lsoa_data
    ):
        """Transition probability lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            start = time.time()
            compartment_service.get_transition_probability("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"

    def test_compartment_data_under_100ms(
        self, compartment_service, susceptible_lsoa_data
    ):
        """Compartment data lookup should complete in under 100ms (AC4)."""
        with patch(
            "src.services.compartment_service.get_lsoa_compartment",
            return_value=susceptible_lsoa_data,
        ):
            start = time.time()
            compartment_service.get_compartment_data("E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert elapsed_ms < 100, f"Lookup took {elapsed_ms:.2f}ms, expected < 100ms"


class TestExceptions:
    """Tests for custom exception classes."""

    def test_lsoa_not_found_error_stores_code(self):
        """LsoaNotFoundError should store the LSOA code."""
        error = LsoaNotFoundError("E01000001")
        assert error.lsoa_code == "E01000001"
        assert "E01000001" in str(error)

    def test_service_unavailable_error_stores_details(self):
        """ServiceUnavailableError should store service name and reason."""
        error = ServiceUnavailableError("TestService", reason="Test reason")
        assert error.service_name == "TestService"
        assert error.reason == "Test reason"
        assert "TestService" in str(error)
        assert "Test reason" in str(error)

    def test_service_unavailable_error_without_reason(self):
        """ServiceUnavailableError should work without reason."""
        error = ServiceUnavailableError("TestService")
        assert error.service_name == "TestService"
        assert error.reason is None
        assert "TestService" in str(error)
