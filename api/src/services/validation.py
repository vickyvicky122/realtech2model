"""Input validation utilities for service layer."""

import re

# LSOA code format: Letter followed by 8 digits (e.g., E01000001, W01000001)
LSOA_CODE_PATTERN = re.compile(r"^[A-Z]\d{8}$")


class ValidationError(Exception):
    """Raised when input validation fails."""

    def __init__(self, field: str, value: str, reason: str) -> None:
        self.field = field
        self.value = value
        self.reason = reason
        super().__init__(f"Invalid {field}: {value} - {reason}")


def validate_lsoa_code(lsoa_code: str) -> str:
    """Validate LSOA code format.

    Args:
        lsoa_code: LSOA code to validate.

    Returns:
        The validated LSOA code (uppercased).

    Raises:
        ValidationError: If the LSOA code format is invalid.
    """
    if not lsoa_code:
        raise ValidationError("lsoa_code", lsoa_code, "LSOA code cannot be empty")

    # Uppercase for consistency
    lsoa_code = lsoa_code.upper()

    if not LSOA_CODE_PATTERN.match(lsoa_code):
        raise ValidationError(
            "lsoa_code",
            lsoa_code,
            "LSOA code must be a letter followed by 8 digits (e.g., E01000001)",
        )

    return lsoa_code
