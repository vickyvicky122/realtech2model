"""Geocoding module for postcode to LSOA/coordinates mapping.

Maps UK postcodes to LSOA codes and lat/lng coordinates.
For MVP, uses a simplified lookup approach.
"""

import hashlib
import re
from pathlib import Path

import pandas as pd
from loguru import logger


def _stable_hash(s: str) -> int:
    """Generate a stable hash that's consistent across Python sessions.

    Python's built-in hash() is randomized for security. This uses MD5
    for deterministic hashing (not for cryptographic purposes).

    Args:
        s: String to hash

    Returns:
        Deterministic integer hash value
    """
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


# Regex pattern for UK postcodes
POSTCODE_PATTERN = re.compile(
    r"^([A-Z]{1,2}[0-9][0-9A-Z]?\s*[0-9][A-Z]{2})$",
    re.IGNORECASE,
)

# London postcode prefixes (for filtering)
LONDON_POSTCODE_PREFIXES = [
    "E", "EC", "N", "NW", "SE", "SW", "W", "WC",
    "BR", "CR", "DA", "EN", "HA", "IG", "KT", "RM",
    "SM", "TW", "UB", "WD",
]


def normalize_postcode(postcode: str | None) -> str | None:
    """Normalize a UK postcode to standard format.

    Args:
        postcode: Raw postcode string

    Returns:
        Normalized postcode (uppercase, single space) or None if invalid
    """
    if postcode is None or pd.isna(postcode):
        return None

    # Remove extra spaces and uppercase
    cleaned = " ".join(str(postcode).upper().split())

    # Validate format
    if POSTCODE_PATTERN.match(cleaned):
        return cleaned

    return None


def is_london_postcode(postcode: str | None) -> bool:
    """Check if a postcode is in Greater London area.

    Args:
        postcode: Normalized postcode

    Returns:
        True if the postcode is in London
    """
    if postcode is None or pd.isna(postcode):
        return False

    # Get outward code (first part before space)
    outward = postcode.split()[0] if " " in postcode else postcode[:4]

    # Check if prefix matches London areas
    for prefix in LONDON_POSTCODE_PREFIXES:
        if outward.startswith(prefix):
            # Make sure it's not a false positive (e.g., "EN" could be Enfield or elsewhere)
            # For "E", "N", "W", "S" prefixes, they should be followed by a number
            if len(prefix) == 1:
                if len(outward) > 1 and outward[1].isdigit():
                    return True
            else:
                return True

    return False


def add_lsoa_codes(
    df: pd.DataFrame,
    postcode_lookup_path: Path | str | None = None,
) -> pd.DataFrame:
    """Add LSOA codes to DataFrame based on postcodes.

    Args:
        df: DataFrame with 'postcode' column
        postcode_lookup_path: Path to postcode→LSOA lookup file (optional)

    Returns:
        DataFrame with 'lsoa_code', 'latitude', 'longitude' columns added
    """
    logger.info("Adding LSOA codes", rows=len(df))
    result = df.copy()

    # Normalize postcodes
    result["postcode_normalized"] = result["postcode"].apply(normalize_postcode)

    # Filter to London postcodes
    result["is_london"] = result["postcode_normalized"].apply(is_london_postcode)
    london_count = result["is_london"].sum()
    logger.info(f"London postcodes: {london_count}/{len(result)}")

    # If lookup file provided, use it
    if postcode_lookup_path is not None:
        lookup_path = Path(postcode_lookup_path)
        if lookup_path.exists():
            result = _apply_postcode_lookup(result, lookup_path)
        else:
            logger.warning(f"Postcode lookup file not found: {lookup_path}")
            result = _generate_placeholder_lsoa(result)
    else:
        # Generate placeholder LSOA codes based on postcode prefix
        result = _generate_placeholder_lsoa(result)

    # Drop temporary columns
    result = result.drop(columns=["postcode_normalized", "is_london"], errors="ignore")

    logger.info(
        "LSOA codes added",
        with_lsoa=result["lsoa_code"].notna().sum(),
        missing_lsoa=result["lsoa_code"].isna().sum(),
    )

    return result


def _apply_postcode_lookup(df: pd.DataFrame, lookup_path: Path) -> pd.DataFrame:
    """Apply postcode lookup from file.

    Args:
        df: DataFrame with postcode_normalized column
        lookup_path: Path to lookup Parquet/CSV file

    Returns:
        DataFrame with lsoa_code, latitude, longitude added
    """
    logger.info("Loading postcode lookup", path=str(lookup_path))

    # Load lookup table
    if lookup_path.suffix == ".parquet":
        lookup = pd.read_parquet(lookup_path)
    else:
        lookup = pd.read_csv(lookup_path)

    # Expected columns: postcode, lsoa_code, latitude, longitude
    lookup = lookup.rename(columns={
        "pcds": "postcode",
        "lsoa11": "lsoa_code",
        "lsoa21": "lsoa_code",
        "lat": "latitude",
        "long": "longitude",
    })

    # Normalize lookup postcodes
    if "postcode" in lookup.columns:
        lookup["postcode"] = lookup["postcode"].apply(normalize_postcode)

    # Merge
    result = df.merge(
        lookup[["postcode", "lsoa_code", "latitude", "longitude"]],
        left_on="postcode_normalized",
        right_on="postcode",
        how="left",
        suffixes=("", "_lookup"),
    )

    # Drop duplicate postcode column from lookup
    result = result.drop(columns=["postcode_lookup"], errors="ignore")

    return result


def _generate_placeholder_lsoa(df: pd.DataFrame) -> pd.DataFrame:
    """Generate placeholder LSOA codes for development/testing.

    Creates synthetic LSOA codes based on postcode district.
    This is a temporary solution until real lookup data is available.

    Args:
        df: DataFrame with postcode_normalized column

    Returns:
        DataFrame with placeholder lsoa_code, latitude, longitude
    """
    logger.warning("Using placeholder LSOA codes - real lookup data not available")

    result = df.copy()

    def get_placeholder_lsoa(postcode: str | None) -> str | None:
        if postcode is None or pd.isna(postcode):
            return None

        # Extract outward code (e.g., "SW1A" from "SW1A 1AA")
        parts = str(postcode).split()
        if not parts:
            return None

        outward = parts[0]

        # Generate a deterministic LSOA code based on outward code
        # Real LSOA codes look like "E01000001"
        # Use stable hash for consistency across Python sessions
        hash_val = _stable_hash(outward) % 100000
        return f"E01{hash_val:06d}"

    result["lsoa_code"] = result["postcode_normalized"].apply(get_placeholder_lsoa)

    # Generate approximate lat/lng for London postcodes
    # Central London is approximately 51.5, -0.1
    # Use stable hash for consistency across Python sessions
    result["latitude"] = 51.5 + (result["lsoa_code"].apply(
        lambda x: (_stable_hash(str(x)) % 1000 - 500) / 2500 if x else None
    ))
    result["longitude"] = -0.1 + (result["lsoa_code"].apply(
        lambda x: (_stable_hash(str(x) + "lng") % 1000 - 500) / 2500 if x else None
    ))

    return result


def filter_london_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Filter DataFrame to only London transactions.

    Args:
        df: DataFrame with postcode column

    Returns:
        Filtered DataFrame with only London postcodes
    """
    logger.info("Filtering to London transactions", total=len(df))

    # Normalize and check if London
    is_london = df["postcode"].apply(normalize_postcode).apply(is_london_postcode)
    result = df[is_london].copy()

    logger.info(
        "London filter applied",
        before=len(df),
        after=len(result),
        removed=len(df) - len(result),
    )

    return result
