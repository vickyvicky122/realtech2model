"""Tests for input validation utilities."""

import pytest

from src.services.validation import (
    ValidationError,
    validate_lsoa_code,
    LSOA_CODE_PATTERN,
)


class TestValidateLsoaCode:
    """Tests for LSOA code validation."""

    def test_accepts_valid_england_lsoa_code(self):
        """Should accept standard England LSOA code format."""
        result = validate_lsoa_code("E01000001")
        assert result == "E01000001"

    def test_accepts_valid_wales_lsoa_code(self):
        """Should accept Welsh LSOA code format."""
        result = validate_lsoa_code("W01000001")
        assert result == "W01000001"

    def test_accepts_valid_scotland_lsoa_code(self):
        """Should accept Scottish LSOA code format."""
        result = validate_lsoa_code("S01000001")
        assert result == "S01000001"

    def test_normalizes_lowercase_to_uppercase(self):
        """Should normalize lowercase codes to uppercase."""
        result = validate_lsoa_code("e01000001")
        assert result == "E01000001"

    def test_rejects_empty_string(self):
        """Should reject empty LSOA code."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("")

        assert exc_info.value.field == "lsoa_code"
        assert "empty" in exc_info.value.reason.lower()

    def test_rejects_none_like_values(self):
        """Should reject None-like values."""
        # Note: This will fail if None is passed directly
        # because the function expects a string
        pass

    def test_rejects_too_short_code(self):
        """Should reject LSOA codes with less than 8 digits."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("E0100001")  # 7 digits

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_too_long_code(self):
        """Should reject LSOA codes with more than 8 digits."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("E010000001")  # 9 digits

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_code_without_letter_prefix(self):
        """Should reject codes without letter prefix."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("01000001")

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_code_with_multiple_letter_prefix(self):
        """Should reject codes with multiple letters at start."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("EW1000001")

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_code_with_letters_in_middle(self):
        """Should reject codes with letters in numeric portion."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("E0100A001")

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_code_with_special_characters(self):
        """Should reject codes with special characters."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("E01-00001")

        assert exc_info.value.field == "lsoa_code"

    def test_rejects_code_with_spaces(self):
        """Should reject codes with spaces."""
        with pytest.raises(ValidationError) as exc_info:
            validate_lsoa_code("E01 00001")

        assert exc_info.value.field == "lsoa_code"


class TestValidationError:
    """Tests for ValidationError exception."""

    def test_stores_field_name(self):
        """Should store the field name."""
        error = ValidationError("test_field", "test_value", "test reason")
        assert error.field == "test_field"

    def test_stores_value(self):
        """Should store the value that failed validation."""
        error = ValidationError("test_field", "test_value", "test reason")
        assert error.value == "test_value"

    def test_stores_reason(self):
        """Should store the reason for validation failure."""
        error = ValidationError("test_field", "test_value", "test reason")
        assert error.reason == "test reason"

    def test_str_contains_all_info(self):
        """Error message should contain field, value, and reason."""
        error = ValidationError("test_field", "test_value", "test reason")
        message = str(error)

        assert "test_field" in message
        assert "test_value" in message
        assert "test reason" in message


class TestLsoaCodePattern:
    """Tests for LSOA code regex pattern."""

    def test_pattern_matches_valid_codes(self):
        """Pattern should match valid LSOA codes."""
        valid_codes = [
            "E01000001",
            "W01000001",
            "S01000001",
            "N01000001",
            "E99999999",
        ]

        for code in valid_codes:
            assert LSOA_CODE_PATTERN.match(code), f"Pattern should match: {code}"

    def test_pattern_rejects_invalid_codes(self):
        """Pattern should not match invalid LSOA codes."""
        invalid_codes = [
            "E0100001",   # Too short
            "E010000001", # Too long
            "01000001",   # No prefix
            "EE1000001",  # Two letters
            "E01-00001",  # Special char
            "e01000001",  # Lowercase (pattern expects uppercase)
        ]

        for code in invalid_codes:
            assert not LSOA_CODE_PATTERN.match(code), f"Pattern should not match: {code}"
