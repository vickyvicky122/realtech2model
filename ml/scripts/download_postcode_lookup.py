#!/usr/bin/env python3
"""Download and prepare postcode-to-LSOA lookup data.

Downloads the ONS Postcode Directory and extracts London postcodes
with their LSOA codes for use in the ML pipeline.
"""

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests
from loguru import logger

# ONS Open Geography Portal - NSPL (National Statistics Postcode Lookup)
# Direct download from ONS geoportal
NSPL_URL = "https://geoportal.statistics.gov.uk/datasets/ons::national-statistics-postcode-lookup-2021-census-february-2024/about"
# Alternative: Use postcodes.io bulk lookup
NSPL_DIRECT_URL = "https://www.arcgis.com/sharing/rest/content/items/d7fbdcc8f0df4eca892cd25bc6e33f81/data"

# Alternative: Use postcodes.io API for smaller lookups
POSTCODES_IO_BULK_URL = "https://api.postcodes.io/postcodes"

OUTPUT_DIR = Path(__file__).parent.parent / "data" / "raw" / "lookups"


def download_nspl():
    """Download NSPL from ONS and extract London postcodes."""
    logger.info("Downloading NSPL from ONS (this may take a few minutes)...")

    # Download ZIP file
    response = requests.get(NSPL_URL, stream=True, timeout=300)
    response.raise_for_status()

    # Extract CSV from ZIP
    with zipfile.ZipFile(io.BytesIO(response.content)) as zf:
        # Find the main data file
        csv_files = [f for f in zf.namelist() if f.endswith('.csv') and 'NSPL' in f]
        if not csv_files:
            csv_files = [f for f in zf.namelist() if f.endswith('.csv')]

        logger.info(f"Found CSV files: {csv_files[:5]}")

        # Read the main NSPL file
        main_file = csv_files[0]
        logger.info(f"Reading {main_file}...")

        with zf.open(main_file) as f:
            # NSPL has many columns, we only need a few
            df = pd.read_csv(
                f,
                usecols=['pcds', 'lsoa21', 'lat', 'long'],
                dtype={'pcds': str, 'lsoa21': str},
                low_memory=False,
            )

    logger.info(f"Loaded {len(df)} postcodes")

    # Rename columns
    df = df.rename(columns={
        'pcds': 'postcode',
        'lsoa21': 'lsoa_code',
        'lat': 'latitude',
        'long': 'longitude',
    })

    # Filter to London postcodes (E, EC, N, NW, SE, SW, W, WC, etc.)
    london_prefixes = ['E', 'EC', 'N', 'NW', 'SE', 'SW', 'W', 'WC',
                       'BR', 'CR', 'DA', 'EN', 'HA', 'IG', 'KT', 'RM',
                       'SM', 'TW', 'UB', 'WD']

    def is_london(postcode):
        if pd.isna(postcode):
            return False
        outward = postcode.split()[0] if ' ' in postcode else postcode[:4]
        for prefix in london_prefixes:
            if len(prefix) == 1:
                if outward.startswith(prefix) and len(outward) > 1 and outward[1].isdigit():
                    return True
            elif outward.startswith(prefix):
                return True
        return False

    london_df = df[df['postcode'].apply(is_london)].copy()
    logger.info(f"London postcodes: {len(london_df)}")

    # Drop rows with missing LSOA
    london_df = london_df.dropna(subset=['lsoa_code'])
    logger.info(f"With LSOA codes: {len(london_df)}")

    # Save to parquet
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "london_postcode_lsoa.parquet"
    london_df.to_parquet(output_path, index=False)
    logger.info(f"Saved to {output_path}")

    # Print stats
    print(f"\n=== LOOKUP FILE CREATED ===")
    print(f"Total postcodes: {len(london_df):,}")
    print(f"Unique LSOAs: {london_df['lsoa_code'].nunique():,}")
    print(f"Sample LSOAs: {london_df['lsoa_code'].head(10).tolist()}")
    print(f"\nFile: {output_path}")

    return output_path


if __name__ == "__main__":
    download_nspl()
