"""Temporal features derived from transaction dates.

Creates features based on time patterns and trends.
"""

import pandas as pd
from loguru import logger


def create_temporal_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create temporal features from transaction dates.

    Args:
        df: DataFrame with 'date' column (datetime)

    Returns:
        DataFrame with additional temporal feature columns
    """
    logger.info("Creating temporal features", rows=len(df))
    result = df.copy()

    # Ensure date is datetime
    if not pd.api.types.is_datetime64_any_dtype(result["date"]):
        result["date"] = pd.to_datetime(result["date"])

    # Extract date components
    result["year"] = result["date"].dt.year
    result["month"] = result["date"].dt.month
    result["quarter"] = result["date"].dt.quarter

    # Day of week (0=Monday, 6=Sunday) - property markets may have weekly patterns
    result["day_of_week"] = result["date"].dt.dayofweek

    # Is weekend sale (might indicate different buyer types)
    result["is_weekend"] = result["day_of_week"].isin([5, 6]).astype(int)

    # Days since epoch (for trend modeling)
    epoch = pd.Timestamp("2000-01-01")
    result["days_since_2000"] = (result["date"] - epoch).dt.days

    logger.info(
        "Temporal features created",
        year_range=(result["year"].min(), result["year"].max()),
        months=result["month"].nunique(),
    )

    return result


def create_price_trends(
    df: pd.DataFrame,
    group_col: str = "lsoa_code",
    windows: list[int] | None = None,
) -> pd.DataFrame:
    """Create rolling price trend features by geographic area.

    Args:
        df: DataFrame with 'date', 'price', and group column
        group_col: Column to group by (e.g., 'lsoa_code', 'district')
        windows: Rolling window sizes in days (default: [30, 90, 365])

    Returns:
        DataFrame with price trend columns
    """
    if windows is None:
        windows = [30, 90, 365]

    logger.info("Creating price trends", group_col=group_col, windows=windows)
    result = df.copy()

    # Sort by date for rolling calculations
    result = result.sort_values("date")

    # Skip if group column doesn't exist
    if group_col not in result.columns:
        logger.warning(f"Group column {group_col} not found, skipping price trends")
        return result

    # Calculate rolling mean price by group
    for window in windows:
        col_name = f"price_trend_{window}d"

        # Create a temporary DataFrame with just what we need for rolling
        temp = result[[group_col, "date", "price"]].copy()
        temp = temp.set_index("date")

        # Group by area and calculate rolling mean (time-based window)
        rolling_means = (
            temp.groupby(group_col)["price"]
            .transform(lambda x: x.rolling(window=f"{window}D", min_periods=1).mean())
        )

        # Reset index to align with original DataFrame
        result[col_name] = rolling_means.values

        # Fill NaN with overall median for that group
        group_medians = result.groupby(group_col)["price"].transform("median")
        result[col_name] = result[col_name].fillna(group_medians)

    logger.info("Price trends created", trend_cols=len(windows))
    return result


def get_temporal_feature_names() -> list[str]:
    """Get list of temporal feature column names.

    Returns:
        List of feature column names
    """
    return [
        "year",
        "month",
        "quarter",
        "day_of_week",
        "is_weekend",
        "days_since_2000",
    ]
