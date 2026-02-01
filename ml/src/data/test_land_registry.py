"""Tests for Land Registry data ingestion module."""

from datetime import datetime
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from src.data.land_registry import (
    COLUMN_NAMES,
    IngestionReport,
    download_price_paid_data,
    get_download_url,
    parse_price_paid_csv,
    save_raw_data,
    validate_records,
    _create_session_with_retries,
)


# Sample CSV data for testing
SAMPLE_CSV = """{12345678-1234-1234-1234-123456789012},250000,2024-01-15 00:00,SW1A 1AA,D,N,F,10,FLAT 1,DOWNING STREET,WESTMINSTER,LONDON,CITY OF WESTMINSTER,GREATER LONDON,A,A
{12345678-1234-1234-1234-123456789013},350000,2024-02-20 00:00,E1 6AN,F,Y,L,25,,COMMERCIAL STREET,SPITALFIELDS,LONDON,TOWER HAMLETS,GREATER LONDON,A,A
{12345678-1234-1234-1234-123456789014},,2024-03-10 00:00,N1 9GU,T,N,F,15,,UPPER STREET,ISLINGTON,LONDON,ISLINGTON,GREATER LONDON,A,A
{12345678-1234-1234-1234-123456789015},450000,,W1K 1AB,S,N,F,5,,PARK LANE,MAYFAIR,LONDON,CITY OF WESTMINSTER,GREATER LONDON,A,A
{12345678-1234-1234-1234-123456789016},550000,2024-04-25 00:00,,D,N,F,1,,KENSINGTON HIGH STREET,KENSINGTON,LONDON,KENSINGTON AND CHELSEA,GREATER LONDON,A,A
"""


class TestGetDownloadUrl:
    """Tests for get_download_url function."""

    def test_yearly_url(self):
        """Should return correct yearly URL."""
        url = get_download_url(year=2024, dataset="yearly")
        assert "pp-2024.csv" in url

    def test_complete_url(self):
        """Should return correct complete dataset URL."""
        url = get_download_url(dataset="complete")
        assert "pp-complete.csv" in url

    def test_monthly_url(self):
        """Should return correct monthly URL."""
        url = get_download_url(dataset="monthly")
        assert "pp-monthly-update" in url

    def test_yearly_requires_year(self):
        """Should raise error if year not provided for yearly dataset."""
        with pytest.raises(ValueError, match="Year is required"):
            get_download_url(dataset="yearly")

    def test_invalid_dataset(self):
        """Should raise error for invalid dataset type."""
        with pytest.raises(ValueError, match="Unknown dataset"):
            get_download_url(dataset="invalid")


class TestParsePricePaidCsv:
    """Tests for parse_price_paid_csv function."""

    def test_parses_valid_csv(self, tmp_path):
        """Should parse CSV with correct column types."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)

        df = parse_price_paid_csv(csv_path)

        assert len(df) == 5
        assert "transaction_id" in df.columns
        assert "price" in df.columns
        assert "postcode" in df.columns
        assert "property_type" in df.columns

    def test_converts_new_build_to_boolean(self, tmp_path):
        """Should convert Y/N to True/False for new_build."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)

        df = parse_price_paid_csv(csv_path)

        assert df.iloc[0]["new_build"] == False  # N -> False
        assert df.iloc[1]["new_build"] == True  # Y -> True

    def test_creates_combined_address(self, tmp_path):
        """Should create combined address field."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)

        df = parse_price_paid_csv(csv_path)

        assert "address" in df.columns
        assert "DOWNING STREET" in df.iloc[0]["address"]

    def test_parses_dates(self, tmp_path):
        """Should parse date column as datetime."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)

        df = parse_price_paid_csv(csv_path)

        assert pd.api.types.is_datetime64_any_dtype(df["date"])


class TestValidateRecords:
    """Tests for validate_records function."""

    def test_accepts_valid_records(self, tmp_path):
        """Should accept records with all required fields."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)

        valid_df, reasons = validate_records(df)

        # First two records are valid
        assert len(valid_df) >= 2

    def test_rejects_missing_price(self, tmp_path):
        """Should reject records with missing price."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)

        valid_df, reasons = validate_records(df)

        assert "missing_price" in reasons
        assert reasons["missing_price"] >= 1

    def test_rejects_missing_date(self, tmp_path):
        """Should reject records with missing date."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)

        valid_df, reasons = validate_records(df)

        assert "missing_date" in reasons

    def test_rejects_missing_postcode(self, tmp_path):
        """Should reject records with missing postcode."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)

        valid_df, reasons = validate_records(df)

        assert "missing_postcode" in reasons

    def test_returns_rejection_summary(self, tmp_path):
        """Should return dict with rejection reasons and counts."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)

        valid_df, reasons = validate_records(df)

        assert isinstance(reasons, dict)
        for key, value in reasons.items():
            assert isinstance(key, str)
            assert isinstance(value, int)


class TestSaveRawData:
    """Tests for save_raw_data function."""

    def test_saves_to_parquet(self, tmp_path):
        """Should save DataFrame to Parquet format."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)
        valid_df, _ = validate_records(df)

        output_dir = tmp_path / "output"
        output_path = save_raw_data(valid_df, output_dir)

        assert output_path.exists()
        assert output_path.suffix == ".parquet"

    def test_uses_date_in_filename(self, tmp_path):
        """Should include source date in filename."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)
        valid_df, _ = validate_records(df)

        output_dir = tmp_path / "output"
        source_date = datetime(2024, 6, 15)
        output_path = save_raw_data(valid_df, output_dir, source_date)

        assert "20240615" in output_path.name

    def test_creates_output_directory(self, tmp_path):
        """Should create output directory if it doesn't exist."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)
        valid_df, _ = validate_records(df)

        output_dir = tmp_path / "nested" / "output" / "dir"
        output_path = save_raw_data(valid_df, output_dir)

        assert output_dir.exists()
        assert output_path.exists()

    def test_saved_file_is_readable(self, tmp_path):
        """Should produce a readable Parquet file."""
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(SAMPLE_CSV)
        df = parse_price_paid_csv(csv_path)
        valid_df, _ = validate_records(df)

        output_dir = tmp_path / "output"
        output_path = save_raw_data(valid_df, output_dir)

        # Read back and verify
        loaded_df = pd.read_parquet(output_path)
        assert len(loaded_df) == len(valid_df)
        assert "price" in loaded_df.columns
        assert "postcode" in loaded_df.columns


class TestIngestionReport:
    """Tests for IngestionReport dataclass."""

    def test_default_values(self):
        """Should have sensible defaults."""
        report = IngestionReport()

        assert report.total_records == 0
        assert report.accepted_records == 0
        assert report.rejected_records == 0
        assert report.rejection_reasons == {}

    def test_log_summary_does_not_raise(self):
        """Should log summary without raising errors."""
        report = IngestionReport(
            total_records=100,
            accepted_records=95,
            rejected_records=5,
            rejection_reasons={"missing_price": 3, "missing_postcode": 2},
        )

        # Should not raise
        report.log_summary()


class TestDownloadPricePaidData:
    """Tests for download_price_paid_data function."""

    def test_creates_session_with_retries(self):
        """Should create session with retry configuration."""
        session = _create_session_with_retries()

        assert session is not None
        # Check that adapters are mounted
        assert "https://" in session.adapters
        assert "http://" in session.adapters

    @patch("src.data.land_registry._create_session_with_retries")
    def test_download_success(self, mock_create_session, tmp_path):
        """Should download file successfully."""
        # Mock the session and response
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.headers = {"content-length": "100"}
        mock_response.iter_content.return_value = [b"test data"]
        mock_session.get.return_value = mock_response
        mock_create_session.return_value = mock_session

        output_path = tmp_path / "test.csv"
        result = download_price_paid_data(output_path, year=2024)

        assert result == output_path
        assert output_path.exists()
        mock_session.get.assert_called_once()

    @patch("src.data.land_registry._create_session_with_retries")
    def test_cleanup_on_failure(self, mock_create_session, tmp_path):
        """Should clean up partial download on failure."""
        import requests

        mock_session = MagicMock()
        mock_session.get.side_effect = requests.RequestException("Network error")
        mock_create_session.return_value = mock_session

        output_path = tmp_path / "test.csv"

        with pytest.raises(requests.RequestException):
            download_price_paid_data(output_path, year=2024)

        # File should not exist after cleanup
        assert not output_path.exists()
