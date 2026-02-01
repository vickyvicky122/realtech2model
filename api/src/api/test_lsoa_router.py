"""Tests for LSOA summary endpoint."""

import time
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.lsoa_router import router
from src.api.middleware.error_handler import register_exception_handlers
from src.api.middleware.error_models import ErrorCode
from src.models.market import LsoaSummaryResponse


@pytest.fixture
def app():
    """Create test FastAPI app with LSOA router and exception handlers."""
    test_app = FastAPI()
    register_exception_handlers(test_app)
    test_app.include_router(router)
    return test_app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def mock_duckdb_client():
    """Create mock DuckDB client."""
    return MagicMock()


@pytest.fixture
def valid_lsoa_data():
    """Create mock data for a valid LSOA."""
    return pd.DataFrame({
        "lsoa_code": ["E01000001"],
        "predicted_price": [450000.0],
        "confidence_interval_lower": [405000.0],
        "confidence_interval_upper": [495000.0],
        "confidence": [0.82],
        "compartment": ["S"],
        "transition_prob": [0.35],
        "yield_pct": [5.8],
        "anomaly_score": [-12.3],
        "signal": ["STRONG_BUY"],
    })


@pytest.fixture
def empty_data():
    """Create empty DataFrame for not found case."""
    return pd.DataFrame()


class TestLsoaSummaryEndpoint:
    """Tests for /lsoa/{code} endpoint."""

    def test_successful_lsoa_summary_returns_200(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Should return 200 with LSOA summary for valid code (AC1)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        assert response.status_code == 200

    def test_response_contains_all_required_fields(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Response should contain all fields in LsoaSummaryResponse (AC5)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        data = response.json()
        assert "lsoa_code" in data
        assert "predicted_price" in data
        assert "confidence_interval" in data
        assert "confidence" in data
        assert "compartment" in data
        assert "transition_prob" in data
        assert "yield_pct" in data
        assert "anomaly_score" in data
        assert "signal" in data
        assert "signal_reason" in data

    def test_response_values_match_expected(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Response values should match expected data (AC1)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        data = response.json()
        assert data["lsoa_code"] == "E01000001"
        assert data["predicted_price"] == 450000.0
        assert data["confidence_interval"] == [405000.0, 495000.0]
        assert data["confidence"] == 0.82
        assert data["compartment"] == "S"
        assert data["transition_prob"] == 0.35
        assert data["yield_pct"] == 5.8
        assert data["anomaly_score"] == -12.3
        assert data["signal"] == "STRONG_BUY"

    def test_invalid_lsoa_format_returns_400(self, app, client, mock_duckdb_client):
        """Should return 400 for invalid LSOA code format."""
        app.state.duckdb = mock_duckdb_client

        response = client.get("/lsoa/INVALID")

        assert response.status_code == 400

    def test_400_error_has_correct_structure(self, app, client, mock_duckdb_client):
        """400 error should have correct error structure."""
        app.state.duckdb = mock_duckdb_client

        response = client.get("/lsoa/INVALID")

        data = response.json()
        assert data["code"] == ErrorCode.VALIDATION_ERROR
        assert "field" in data["details"]
        assert "reason" in data["details"]

    def test_nonexistent_lsoa_returns_404(
        self, app, client, mock_duckdb_client, empty_data
    ):
        """Should return 404 for valid format but nonexistent LSOA code (AC2)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=empty_data,
        ):
            # Use valid format that doesn't exist in data
            response = client.get("/lsoa/E99999999")

        assert response.status_code == 404

    def test_404_error_has_correct_structure(
        self, app, client, mock_duckdb_client, empty_data
    ):
        """404 error should have correct error structure (AC2)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=empty_data,
        ):
            response = client.get("/lsoa/E99999999")

        data = response.json()
        assert data["error"] == "LSOA not found"
        assert data["code"] == ErrorCode.LSOA_NOT_FOUND
        assert data["details"]["lsoa_code"] == "E99999999"

    def test_duckdb_unavailable_returns_503(self, app, client):
        """Should return 503 when DuckDB unavailable (AC4)."""
        app.state.duckdb = None

        response = client.get("/lsoa/E01000001")

        assert response.status_code == 503

    def test_503_error_has_correct_structure(self, app, client):
        """503 error should have correct error structure (AC4)."""
        app.state.duckdb = None

        response = client.get("/lsoa/E01000001")

        data = response.json()
        assert data["code"] == ErrorCode.SERVICE_UNAVAILABLE

    def test_response_time_under_500ms(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Response time should be under 500ms (AC3)."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            start = time.time()
            response = client.get("/lsoa/E01000001")
            elapsed_ms = (time.time() - start) * 1000

        assert response.status_code == 200
        assert elapsed_ms < 500, f"Response took {elapsed_ms:.2f}ms, expected < 500ms"

    def test_returns_json_content_type(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Should return application/json content type."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        assert response.headers["content-type"] == "application/json"

    def test_unexpected_exception_returns_500(self, app, client, mock_duckdb_client):
        """Should return 500 for unexpected exceptions."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            side_effect=RuntimeError("Unexpected database error"),
        ):
            response = client.get("/lsoa/E01000001")

        assert response.status_code == 500
        data = response.json()
        assert data["code"] == ErrorCode.INTERNAL_ERROR


class TestLsoaSummarySignalReasons:
    """Tests for signal reason generation."""

    def test_strong_buy_signal_has_reason(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """STRONG_BUY signal should include reason."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        data = response.json()
        assert data["signal"] == "STRONG_BUY"
        assert len(data["signal_reason"]) > 0

    def test_hold_signal_has_reason(self, app, client, mock_duckdb_client):
        """HOLD signal should include reason."""
        app.state.duckdb = mock_duckdb_client

        hold_data = pd.DataFrame({
            "lsoa_code": ["E01000002"],
            "predicted_price": [520000.0],
            "confidence_interval_lower": [468000.0],
            "confidence_interval_upper": [572000.0],
            "confidence": [0.75],
            "compartment": ["I"],
            "transition_prob": [0.0],
            "yield_pct": [4.2],
            "anomaly_score": [5.0],
            "signal": ["HOLD"],
        })

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=hold_data,
        ):
            response = client.get("/lsoa/E01000002")

        data = response.json()
        assert data["signal"] == "HOLD"
        assert len(data["signal_reason"]) > 0

    def test_filtered_signal_mentions_confidence(
        self, app, client, mock_duckdb_client
    ):
        """FILTERED signal reason should mention confidence."""
        app.state.duckdb = mock_duckdb_client

        filtered_data = pd.DataFrame({
            "lsoa_code": ["E01000003"],
            "predicted_price": [380000.0],
            "confidence_interval_lower": [300000.0],
            "confidence_interval_upper": [460000.0],
            "confidence": [0.35],
            "compartment": ["S"],
            "transition_prob": [0.25],
            "yield_pct": [6.0],
            "anomaly_score": [-8.0],
            "signal": ["FILTERED"],
        })

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=filtered_data,
        ):
            response = client.get("/lsoa/E01000003")

        data = response.json()
        assert data["signal"] == "FILTERED"
        assert "confidence" in data["signal_reason"].lower()


class TestLsoaCodeFormats:
    """Tests for various LSOA code formats."""

    def test_accepts_standard_lsoa_code(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Should accept standard LSOA code format."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/E01000001")

        assert response.status_code == 200

    def test_accepts_different_lsoa_prefixes(
        self, app, client, mock_duckdb_client
    ):
        """Should accept different LSOA code prefixes."""
        app.state.duckdb = mock_duckdb_client

        # Welsh LSOA code
        welsh_data = pd.DataFrame({
            "lsoa_code": ["W01000001"],
            "predicted_price": [250000.0],
            "confidence_interval_lower": [225000.0],
            "confidence_interval_upper": [275000.0],
            "confidence": [0.70],
            "compartment": ["S"],
            "transition_prob": [0.20],
            "yield_pct": [4.5],
            "anomaly_score": [-5.0],
            "signal": ["BUY"],
        })

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=welsh_data,
        ):
            response = client.get("/lsoa/W01000001")

        assert response.status_code == 200
        assert response.json()["lsoa_code"] == "W01000001"

    def test_accepts_lowercase_lsoa_code(
        self, app, client, mock_duckdb_client, valid_lsoa_data
    ):
        """Should accept and normalize lowercase LSOA codes."""
        app.state.duckdb = mock_duckdb_client

        with patch(
            "src.services.lsoa_service.get_lsoa_full_summary",
            return_value=valid_lsoa_data,
        ):
            response = client.get("/lsoa/e01000001")

        assert response.status_code == 200

    def test_rejects_too_short_code(self, app, client, mock_duckdb_client):
        """Should reject LSOA codes that are too short."""
        app.state.duckdb = mock_duckdb_client

        response = client.get("/lsoa/E0100001")  # 7 digits instead of 8

        assert response.status_code == 400

    def test_rejects_too_long_code(self, app, client, mock_duckdb_client):
        """Should reject LSOA codes that are too long."""
        app.state.duckdb = mock_duckdb_client

        response = client.get("/lsoa/E010000001")  # 9 digits instead of 8

        assert response.status_code == 400

    def test_rejects_missing_prefix(self, app, client, mock_duckdb_client):
        """Should reject LSOA codes without letter prefix."""
        app.state.duckdb = mock_duckdb_client

        response = client.get("/lsoa/010000001")

        assert response.status_code == 400
