"""Land Registry Price Paid Data ingestion module.

Downloads, parses, validates, and stores Land Registry transaction data.
Source: https://www.gov.uk/government/statistical-data-sets/price-paid-data-downloads
"""

import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from loguru import logger

# Land Registry CSV column names (the CSV has no headers)
COLUMN_NAMES = [
    "transaction_id",
    "price",
    "date",
    "postcode",
    "property_type",
    "new_build",
    "tenure",
    "paon",
    "saon",
    "street",
    "locality",
    "town",
    "district",
    "county",
    "ppd_category",
    "record_status",
]

# Required fields for validation
REQUIRED_FIELDS = ["price", "postcode", "date"]

# Property type mapping
PROPERTY_TYPES = {
    "D": "Detached",
    "S": "Semi-detached",
    "T": "Terraced",
    "F": "Flat/Maisonette",
    "O": "Other",
}

# Base URL for Land Registry data (HTTPS for secure transfer)
BASE_URL = "https://prod.publicdata.landregistry.gov.uk.s3-website-eu-west-1.amazonaws.com"

# Retry configuration for network resilience
MAX_RETRIES = 3
RETRY_BACKOFF_FACTOR = 1.0
RETRY_STATUS_CODES = [429, 500, 502, 503, 504]


@dataclass
class IngestionReport:
    """Report of ingestion process results."""

    total_records: int = 0
    accepted_records: int = 0
    rejected_records: int = 0
    rejection_reasons: dict[str, int] = field(default_factory=dict)
    source_file: str = ""
    output_file: str = ""
    duration_seconds: float = 0.0

    def log_summary(self) -> None:
        """Log a summary of the ingestion report."""
        logger.info(
            "Ingestion complete",
            total=self.total_records,
            accepted=self.accepted_records,
            rejected=self.rejected_records,
            source=self.source_file,
            output=self.output_file,
            duration_s=round(self.duration_seconds, 2),
        )
        if self.rejection_reasons:
            logger.info("Rejection reasons", **self.rejection_reasons)


def get_download_url(
    year: int | None = None,
    dataset: Literal["complete", "monthly", "yearly"] = "yearly",
) -> str:
    """Get the download URL for Land Registry data.

    Args:
        year: Year for yearly dataset (e.g., 2024)
        dataset: Type of dataset to download

    Returns:
        URL string for the dataset
    """
    if dataset == "complete":
        return f"{BASE_URL}/pp-complete.csv"
    elif dataset == "monthly":
        return f"{BASE_URL}/pp-monthly-update-new-version.csv"
    elif dataset == "yearly":
        if year is None:
            raise ValueError("Year is required for yearly dataset")
        return f"{BASE_URL}/pp-{year}.csv"
    else:
        raise ValueError(f"Unknown dataset type: {dataset}")


def _create_session_with_retries() -> requests.Session:
    """Create a requests session with retry logic.

    Returns:
        Session configured with retries
    """
    session = requests.Session()
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=RETRY_BACKOFF_FACTOR,
        status_forcelist=RETRY_STATUS_CODES,
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def download_price_paid_data(
    output_path: Path,
    year: int | None = None,
    dataset: Literal["complete", "monthly", "yearly"] = "yearly",
    timeout: int = 300,
) -> Path:
    """Download Land Registry Price Paid data.

    Args:
        output_path: Path to save the downloaded CSV
        year: Year for yearly dataset
        dataset: Type of dataset to download
        timeout: Request timeout in seconds

    Returns:
        Path to the downloaded file

    Raises:
        requests.HTTPError: If download fails after retries
    """
    url = get_download_url(year, dataset)
    logger.info("Downloading Land Registry data", url=url)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Use session with retry logic
    session = _create_session_with_retries()

    try:
        response = session.get(url, timeout=timeout, stream=True)
        response.raise_for_status()

        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0
        last_logged_mb = 0

        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                downloaded += len(chunk)

                # Log progress every 10MB
                if total_size > 0:
                    current_mb = downloaded // (10 * 1024 * 1024)
                    if current_mb > last_logged_mb:
                        progress = (downloaded / total_size) * 100
                        logger.debug(f"Download progress: {progress:.1f}%")
                        last_logged_mb = current_mb

        logger.info("Download complete", path=str(output_path), size_mb=downloaded / 1024 / 1024)
        return output_path

    except requests.RequestException as e:
        # Clean up partial download on failure
        if output_path.exists():
            output_path.unlink()
            logger.debug("Cleaned up partial download")
        raise


def parse_price_paid_csv(filepath: Path) -> pd.DataFrame:
    """Parse Land Registry CSV file into a DataFrame.

    Args:
        filepath: Path to the CSV file

    Returns:
        DataFrame with parsed and typed columns
    """
    logger.info("Parsing CSV file", path=str(filepath))

    df = pd.read_csv(
        filepath,
        names=COLUMN_NAMES,
        dtype={
            "transaction_id": str,
            "price": "Int64",  # Nullable integer
            "postcode": str,
            "property_type": str,
            "new_build": str,
            "tenure": str,
            "paon": str,
            "saon": str,
            "street": str,
            "locality": str,
            "town": str,
            "district": str,
            "county": str,
            "ppd_category": str,
            "record_status": str,
        },
        parse_dates=["date"],
        low_memory=False,
    )

    # Convert new_build Y/N to boolean
    df["new_build"] = df["new_build"].map({"Y": True, "N": False})

    # Combine address fields
    df["address"] = (
        df["paon"].fillna("")
        + " "
        + df["saon"].fillna("")
        + " "
        + df["street"].fillna("")
    ).str.strip()

    logger.info("Parsed CSV", rows=len(df))
    return df


def validate_records(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Validate records and return valid ones with rejection summary.

    Args:
        df: DataFrame to validate

    Returns:
        Tuple of (valid DataFrame, rejection reasons dict)
    """
    logger.info("Validating records", total=len(df))
    rejection_reasons: dict[str, int] = {}
    valid_mask = pd.Series(True, index=df.index)

    # Check required fields
    for field in REQUIRED_FIELDS:
        missing = df[field].isna()
        if missing.any():
            count = missing.sum()
            rejection_reasons[f"missing_{field}"] = int(count)
            valid_mask &= ~missing
            logger.warning(f"Records missing {field}", count=count)

    # Check for invalid price (must be positive)
    invalid_price = (df["price"] <= 0) & df["price"].notna()
    if invalid_price.any():
        count = invalid_price.sum()
        rejection_reasons["invalid_price"] = int(count)
        valid_mask &= ~invalid_price
        logger.warning("Records with invalid price", count=count)

    # Check for invalid property type
    valid_types = set(PROPERTY_TYPES.keys())
    invalid_type = ~df["property_type"].isin(valid_types) & df["property_type"].notna()
    if invalid_type.any():
        count = invalid_type.sum()
        rejection_reasons["invalid_property_type"] = int(count)
        valid_mask &= ~invalid_type
        logger.warning("Records with invalid property type", count=count)

    valid_df = df[valid_mask].copy()
    logger.info(
        "Validation complete",
        valid=len(valid_df),
        rejected=len(df) - len(valid_df),
    )

    return valid_df, rejection_reasons


def save_raw_data(
    df: pd.DataFrame,
    output_dir: Path,
    source_date: datetime | None = None,
) -> Path:
    """Save validated data to Parquet format.

    Args:
        df: DataFrame to save
        output_dir: Directory to save the file
        source_date: Date to use in filename (defaults to today)

    Returns:
        Path to the saved file
    """
    if source_date is None:
        source_date = datetime.now()

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = f"land_registry_{source_date.strftime('%Y%m%d')}.parquet"
    output_path = output_dir / filename

    # Select columns to save
    columns_to_save = [
        "transaction_id",
        "price",
        "date",
        "postcode",
        "property_type",
        "new_build",
        "tenure",
        "address",
        "town",
        "district",
        "county",
    ]

    df_to_save = df[columns_to_save].copy()
    df_to_save.to_parquet(output_path, index=False)

    logger.info("Saved to Parquet", path=str(output_path), rows=len(df_to_save))
    return output_path


def ingest_land_registry_data(
    year: int,
    output_dir: Path | str = "data/raw/land_registry",
    temp_dir: Path | str | None = None,
    cleanup: bool = True,
) -> IngestionReport:
    """Complete ingestion pipeline for Land Registry data.

    Downloads, parses, validates, and saves Land Registry data for a given year.

    Args:
        year: Year to download
        output_dir: Directory to save processed Parquet file
        temp_dir: Directory for temporary CSV download (defaults to system temp)
        cleanup: Whether to delete the temporary CSV after processing

    Returns:
        IngestionReport with processing statistics
    """
    start_time = time.time()
    report = IngestionReport()

    output_dir = Path(output_dir)

    # Use system temp directory if not specified (cross-platform)
    if temp_dir is None:
        temp_dir = Path(tempfile.gettempdir())
    else:
        temp_dir = Path(temp_dir)

    # Download
    csv_path = temp_dir / f"land_registry_{year}.csv"
    report.source_file = str(csv_path)

    try:
        download_price_paid_data(csv_path, year=year, dataset="yearly")

        # Parse
        df = parse_price_paid_csv(csv_path)
        report.total_records = len(df)

        # Validate
        valid_df, rejection_reasons = validate_records(df)
        report.accepted_records = len(valid_df)
        report.rejected_records = report.total_records - report.accepted_records
        report.rejection_reasons = rejection_reasons

        # Save
        source_date = datetime(year, 12, 31)  # Use end of year as source date
        output_path = save_raw_data(valid_df, output_dir, source_date)
        report.output_file = str(output_path)

    except requests.RequestException as e:
        logger.error("Download failed", error=str(e))
        raise
    finally:
        # Cleanup temp file regardless of success/failure
        if cleanup and csv_path.exists():
            csv_path.unlink()
            logger.debug("Cleaned up temporary file", path=str(csv_path))

    report.duration_seconds = time.time() - start_time
    report.log_summary()

    return report
