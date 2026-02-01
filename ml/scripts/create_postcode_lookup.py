#!/usr/bin/env python3
"""Create postcode-to-LSOA lookup using postcodes.io API.

Extracts unique postcodes from Land Registry data and looks them up
via the free postcodes.io API to get real LSOA codes.
"""

import time
from pathlib import Path

import pandas as pd
import requests
from loguru import logger

# postcodes.io bulk lookup endpoint (max 100 per request)
POSTCODES_IO_URL = "https://api.postcodes.io/postcodes"
BATCH_SIZE = 100

DATA_DIR = Path(__file__).parent.parent / "data"
OUTPUT_PATH = DATA_DIR / "raw" / "lookups" / "london_postcode_lsoa.parquet"


def load_unique_postcodes() -> list[str]:
    """Load unique postcodes from Land Registry data."""
    lr_path = DATA_DIR / "raw" / "land_registry" / "land_registry_20241231.parquet"

    if not lr_path.exists():
        raise FileNotFoundError(f"Land Registry data not found: {lr_path}")

    df = pd.read_parquet(lr_path, columns=['postcode'])

    # Normalize and get unique
    postcodes = df['postcode'].dropna().str.strip().str.upper().unique().tolist()
    logger.info(f"Found {len(postcodes)} unique postcodes")

    return postcodes


def lookup_postcodes_batch(postcodes: list[str]) -> list[dict]:
    """Look up a batch of postcodes via postcodes.io API."""
    response = requests.post(
        POSTCODES_IO_URL,
        json={"postcodes": postcodes},
        timeout=30,
    )
    response.raise_for_status()

    results = []
    for item in response.json()["result"]:
        if item["result"] is not None:
            r = item["result"]
            results.append({
                "postcode": r["postcode"],
                "lsoa_code": r.get("codes", {}).get("lsoa"),  # 2011 LSOA
                "lsoa21_code": r.get("codes", {}).get("lsoa_2021"),  # 2021 LSOA
                "latitude": r.get("latitude"),
                "longitude": r.get("longitude"),
            })

    return results


def create_lookup():
    """Create the postcode-to-LSOA lookup file."""
    postcodes = load_unique_postcodes()

    all_results = []
    total_batches = (len(postcodes) + BATCH_SIZE - 1) // BATCH_SIZE

    logger.info(f"Looking up {len(postcodes)} postcodes in {total_batches} batches...")

    for i in range(0, len(postcodes), BATCH_SIZE):
        batch = postcodes[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1

        try:
            results = lookup_postcodes_batch(batch)
            all_results.extend(results)

            if batch_num % 10 == 0:
                logger.info(f"Batch {batch_num}/{total_batches}: {len(all_results)} postcodes mapped")

            # Rate limiting - postcodes.io allows ~50 req/sec for bulk
            time.sleep(0.05)

        except Exception as e:
            logger.warning(f"Batch {batch_num} failed: {e}")
            time.sleep(1)  # Back off on errors

    # Convert to DataFrame
    df = pd.DataFrame(all_results)

    # Prefer 2021 LSOA codes, fall back to 2011
    df["lsoa_code"] = df["lsoa21_code"].fillna(df["lsoa_code"])
    df = df.drop(columns=["lsoa21_code"])

    # Remove rows without LSOA
    df = df.dropna(subset=["lsoa_code"])

    logger.info(f"Successfully mapped {len(df)} postcodes to LSOAs")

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
