"""Tests for predict endpoint."""

import time
from unittest.mock import MagicMock, patch
import pandas as pd

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.predict_router import lookup_lsoa_code, router
from src.ml.predictor import PredictionResult


@pytest.fixture
def app():
    """Create test FastAPI app with predict router."""
    test_app = FastAPI()
    test_app.include_router(router)
    return test_app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_predictor():
    """Create mock Predictor that returns valid predictions."""
    predictor = MagicMock()
    predictor.predict.return_value = PredictionResult(
        predicted_price=450000.0,
        confidence_interval=(405000.0, 495000.0),
        confidence=0.82,
        lsoa_code="E01000001",
    )
    return predictor


@pytest.fixture
def mock_duckdb_client():
    """Create mock DuckDB client."""
    client = MagicMock()
    return client


@pytest.fixture
def valid_request_body():
    """Create valid prediction request body."""
    return {
        "lng": -0.1276,
        "lat": 51.5074,
        "features": {
            "property_type": "flat",
            "bedrooms": 2,
            "bathrooms": 1,
        },
    }


class TestLookupLsoaCode:
    """Test LSOA lookup helper function."""

    def test_lookup_with_result(self):
        """Should return LSOA code when found."""
        mock_client = MagicMock()
        mock_df = pd.DataFrame({"lsoa_code": ["E01000001"]})

        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            return_value=mock_df,
        ):
            result = lookup_lsoa_code(mock_client, -0.1276, 51.5074)

        assert result == "E01000001"

    def test_lookup_no_result(self):
        """Should return None when no LSOA found."""
        mock_client = MagicMock()
        mock_df = pd.DataFrame()

        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            return_value=mock_df,
        ):
            result = lookup_lsoa_code(mock_client, -0.1276, 51.5074)

        assert result is None

    def test_lookup_client_none(self):
        """Should return None when client is None."""
        result = lookup_lsoa_code(None, -0.1276, 51.5074)
        assert result is None

    def test_lookup_exception_handled(self):
        """Should return None on exception."""
        mock_client = MagicMock()

        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            side_effect=Exception("Query failed"),
        ):
            result = lookup_lsoa_code(mock_client, -0.1276, 51.5074)

        assert result is None


class TestPredictEndpoint:
    """Test /predict endpoint."""

    def test_successful_prediction(
        self, app, client, mock_predictor, mock_duckdb_client, valid_request_body
    ):
        """Should return 200 with prediction for valid request (AC1)."""
        app.state.predictor = mock_predictor
        app.state.duckdb = mock_duckdb_client

        # Mock LSOA lookup
        mock_df = pd.DataFrame({"lsoa_code": ["E01000001"]})
        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            return_value=mock_df,
        ):
            response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 200
        data = response.json()
        assert data["predicted_price"] == 450000.0
        assert data["confidence_interval"] == [405000.0, 495000.0]
        assert data["confidence"] == 0.82
        assert data["lsoa_code"] == "E01000001"

    def test_confidence_interval_has_both_bounds(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Response should include both lower and upper bounds (AC5)."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 200
        data = response.json()
        ci = data["confidence_interval"]
        assert isinstance(ci, list)
        assert len(ci) == 2
        assert ci[0] < ci[1]  # lower < upper

    def test_coordinates_outside_london_returns_400(
        self, app, client, mock_predictor
    ):
        """Should return 400 for coordinates outside London (AC2)."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        # Configure predictor to raise ValueError for out-of-bounds
        mock_predictor.predict.side_effect = ValueError(
            "Coordinates outside London bounds"
        )

        request_body = {
            "lng": 0.5,  # Outside London bounds
            "lat": 51.5,
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)

        assert response.status_code == 400
        data = response.json()["detail"]
        assert data["code"] == "INVALID_COORDINATES"
        assert "Coordinates outside London" in data["error"]

    def test_missing_required_fields_returns_422(self, app, client, mock_predictor):
        """Should return 422 for missing required fields (AC3)."""
        app.state.predictor = mock_predictor

        # Missing 'features' field
        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
        }

        response = client.post("/predict", json=request_body)

        assert response.status_code == 422

    def test_invalid_coordinates_format_returns_422(
        self, app, client, mock_predictor
    ):
        """Should return 422 for invalid coordinate format."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": "not_a_number",
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)

        assert response.status_code == 422

    def test_missing_feature_fields_returns_422(self, app, client, mock_predictor):
        """Should return 422 for missing feature fields."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                # Missing bedrooms and bathrooms
            },
        }

        response = client.post("/predict", json=request_body)

        assert response.status_code == 422

    def test_model_not_loaded_returns_503(self, app, client):
        """Should return 503 when model not loaded (AC6)."""
        app.state.predictor = None
        app.state.duckdb = None

        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)

        assert response.status_code == 503
        data = response.json()["detail"]
        assert data["code"] == "SERVICE_UNAVAILABLE"

    def test_predictor_runtime_error_returns_503(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Should return 503 when predictor raises RuntimeError."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None
        mock_predictor.predict.side_effect = RuntimeError("Model not loaded")

        response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 503
        data = response.json()["detail"]
        assert data["code"] == "SERVICE_UNAVAILABLE"

    def test_unexpected_exception_returns_500(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Should return 500 when predictor raises unexpected exception."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None
        # Simulate an unexpected error (not ValueError or RuntimeError)
        mock_predictor.predict.side_effect = TypeError("Unexpected type error")

        response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 500
        data = response.json()["detail"]
        assert data["code"] == "INTERNAL_ERROR"
        assert data["error"] == "Internal server error"

    def test_response_time_under_2_seconds(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Response time should be under 2 seconds (AC4)."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        start = time.time()
        response = client.post("/predict", json=valid_request_body)
        elapsed = time.time() - start

        assert response.status_code == 200
        assert elapsed < 2.0, f"Response took {elapsed:.2f}s, expected < 2s"

    def test_lsoa_code_included_in_response(
        self, app, client, mock_predictor, mock_duckdb_client, valid_request_body
    ):
        """Response should include LSOA code when available (AC1)."""
        app.state.predictor = mock_predictor
        app.state.duckdb = mock_duckdb_client

        mock_df = pd.DataFrame({"lsoa_code": ["E01000123"]})
        mock_predictor.predict.return_value = PredictionResult(
            predicted_price=500000.0,
            confidence_interval=(450000.0, 550000.0),
            confidence=0.75,
            lsoa_code="E01000123",
        )

        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            return_value=mock_df,
        ):
            response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 200
        data = response.json()
        assert data["lsoa_code"] == "E01000123"

    def test_lsoa_code_null_when_lookup_fails(
        self, app, client, mock_predictor, mock_duckdb_client, valid_request_body
    ):
        """LSOA code should be null when lookup fails gracefully."""
        app.state.predictor = mock_predictor
        app.state.duckdb = mock_duckdb_client

        mock_predictor.predict.return_value = PredictionResult(
            predicted_price=500000.0,
            confidence_interval=(450000.0, 550000.0),
            confidence=0.75,
            lsoa_code=None,
        )

        with patch(
            "src.api.predict_router.get_lsoa_by_coordinates",
            side_effect=Exception("Query failed"),
        ):
            response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 200
        data = response.json()
        assert data["lsoa_code"] is None

    def test_optional_floor_area_included(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Optional floor_area_sqm should be included in prediction."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        valid_request_body["features"]["floor_area_sqm"] = 75.0

        response = client.post("/predict", json=valid_request_body)

        assert response.status_code == 200
        # Verify predictor was called with floor_area_sqm
        call_kwargs = mock_predictor.predict.call_args[1]
        assert "floor_area_sqm" in call_kwargs["features"]
        assert call_kwargs["features"]["floor_area_sqm"] == 75.0

    def test_returns_json_content_type(
        self, app, client, mock_predictor, valid_request_body
    ):
        """Should return application/json content type."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        response = client.post("/predict", json=valid_request_body)

        assert response.headers["content-type"] == "application/json"

    def test_coordinates_at_boundary_accepted(self, app, client, mock_predictor):
        """Coordinates at London boundary should be accepted."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        # Test at boundary values
        request_body = {
            "lng": -0.51,  # Min longitude
            "lat": 51.28,  # Min latitude
            "features": {
                "property_type": "detached",
                "bedrooms": 4,
                "bathrooms": 2,
            },
        }

        response = client.post("/predict", json=request_body)

        # Should pass Pydantic validation
        # (predictor mock returns success)
        assert response.status_code == 200


class TestPredictEndpointValidation:
    """Test Pydantic validation on predict endpoint."""

    def test_lng_below_minimum_rejected(self, app, client, mock_predictor):
        """Longitude below -0.51 should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.52,  # Below minimum
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_lng_above_maximum_rejected(self, app, client, mock_predictor):
        """Longitude above 0.33 should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": 0.34,  # Above maximum
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_lat_below_minimum_rejected(self, app, client, mock_predictor):
        """Latitude below 51.28 should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.27,  # Below minimum
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_lat_above_maximum_rejected(self, app, client, mock_predictor):
        """Latitude above 51.69 should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.70,  # Above maximum
            "features": {
                "property_type": "flat",
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_bedrooms_negative_rejected(self, app, client, mock_predictor):
        """Negative bedrooms should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": -1,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_bedrooms_above_maximum_rejected(self, app, client, mock_predictor):
        """Bedrooms above 10 should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
            "features": {
                "property_type": "flat",
                "bedrooms": 11,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_invalid_property_type_rejected(self, app, client, mock_predictor):
        """Invalid property type should be rejected."""
        app.state.predictor = mock_predictor

        request_body = {
            "lng": -0.1276,
            "lat": 51.5074,
            "features": {
                "property_type": "mansion",  # Invalid type
                "bedrooms": 2,
                "bathrooms": 1,
            },
        }

        response = client.post("/predict", json=request_body)
        assert response.status_code == 422

    def test_valid_property_types_accepted(self, app, client, mock_predictor):
        """All valid property types should be accepted."""
        app.state.predictor = mock_predictor
        app.state.duckdb = None

        valid_types = ["detached", "semi-detached", "terraced", "flat"]
        for prop_type in valid_types:
            request_body = {
                "lng": -0.1276,
                "lat": 51.5074,
                "features": {
                    "property_type": prop_type,
                    "bedrooms": 2,
                    "bathrooms": 1,
                },
            }

            response = client.post("/predict", json=request_body)
            assert response.status_code == 200, f"Property type {prop_type} should be accepted"
