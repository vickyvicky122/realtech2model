#!/usr/bin/env python3
"""Create London postcode-to-LSOA lookup using postcodes.io API.

Filters to London postcodes first to reduce API calls significantly.
"""

import time
from pathlib import Path

import pandas as pd
import requests
from loguru import logger

POSTCODES_IO_URL = "https://api.postcodes.io/postcodes"
BATCH_SIZE = 100

DATA_DIR = Path(__file__).parent.parent / "data"
OUTPUT_PATH = DATA_DIR / "raw" / "lookups" / "london_postcode_lsoa.parquet"

# London postcode prefixes
LONDON_PREFIXES = [
    "E", "EC", "N", "NW", "SE", "SW", "W", "WC",
    "BR", "CR", "DA", "EN", "HA", "IG", "KT", "RM",
    "SM", "TW", "UB", "WD",
]


def is_london_postcode(postcode: str) -> bool:
    """Check if postcode is in London area."""
    if pd.isna(postcode):
        return False
    outward = postcode.strip().upper().split()[0] if ' ' in str(postcode) else str(postcode)[:4]
    for prefix in LONDON_PREFIXES:
        if len(prefix) == 1:
            if outward.startswith(prefix) and len(outward) > 1 and outward[1].isdigit():
                return True
        elif outward.startswith(prefix):
            return True
    return False


def load_london_postcodes() -> list[str]:
    """Load unique London postcodes from Land Registry data."""
    lr_path = DATA_DIR / "raw" / "land_registry" / "land_registry_20241231.parquet"

    if not lr_path.exists():
        raise FileNotFoundError(f"Land Registry data not found: {lr_path}")

    df = pd.read_parquet(lr_path, columns=['postcode'])

    # Normalize
    postcodes = df['postcode'].dropna().str.strip().str.upper()

    # Filter to London
    london_mask = postcodes.apply(is_london_postcode)
    london_postcodes = postcodes[london_mask].unique().tolist()

    logger.info(f"Found {len(london_postcodes)} unique London postcodes (from {len(df)} total)")

    return london_postcodes


def lookup_postcodes_batch(postcodes: list[str]) -> list[dict]:
    """Look up a batch of postcodes via postcodes.io API."""
    response = requests.post(
        POSTCODES_IO_URL,
        json={"postcodes": postcodes},
        timeout=60,
    )
    response.raise_for_status()

    results = []
    for item in response.json()["result"]:
        if item["result"] is not None:
            r = item["result"]
            results.append({
                "postcode": r["postcode"],
                "lsoa_code": r.get("codes", {}).get("lsoa_2021") or r.get("codes", {}).get("lsoa"),
                "latitude": r.get("latitude"),
                "longitude": r.get("longitude"),
            })

    return results


def create_lookup():
    """Create the postcode-to-LSOA lookup file."""
    postcodes = load_london_postcodes()

    all_results = []
    total_batches = (len(postcodes) + BATCH_SIZE - 1) // BATCH_SIZE

    logger.info(f"Looking up {len(postcodes)} London postcodes in {total_batches} batches...")

    for i in range(0, len(postcodes), BATCH_SIZE):
        batch = postcodes[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1

        try:
            results = lookup_postcodes_batch(batch)
            all_results.extend(results)

            if batch_num % 50 == 0 or batch_num == total_batches:
                logger.info(f"Batch {batch_num}/{total_batches}: {len(all_results)} postcodes mapped")

            time.sleep(0.02)  # Rate limit

        except Exception as e:
            logger.warning(f"Batch {batch_num} failed: {e}")
            time.sleep(2)

    # Convert to DataFrame
    df = pd.DataFrame(all_results)
    df = df.dropna(subset=["lsoa_code"])

    logger.info(f"Successfully mapped {len(df)} postcodes to {df['lsoa_code'].nunique()} unique LSOAs")

    # Save
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUTPUT_PATH, index=False)

    print(f"\n=== LOOKUP FILE CREATED ===")
    print(f"Total postcodes: {len(df):,}")
    print(f"Unique LSOAs: {df['lsoa_code'].nunique():,}")
    print(f"Sample LSOAs: {df['lsoa_code'].head(10).tolist()}")
    print(f"\nFile: {OUTPUT_PATH}")

    return OUTPUT_PATH


if __name__ == "__main__":
    create_lookup()
