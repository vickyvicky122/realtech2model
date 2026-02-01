"""Hedonic features derived from property characteristics.

Creates features based on property type, tenure, and condition.
"""

import numpy as np
import pandas as pd
from loguru import logger


# Property type categories
PROPERTY_TYPES = ["D", "S", "T", "F", "O"]


def create_hedonic_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create hedonic features from property characteristics.

    Args:
        df: DataFrame with columns: property_type, tenure, new_build, price

    Returns:
        DataFrame with additional hedonic feature columns
    """
    logger.info("Creating hedonic features", rows=len(df))
    result = df.copy()

    # One-hot encode property type
    for ptype in PROPERTY_TYPES:
        col_name = f"property_type_{ptype}"
        result[col_name] = (result["property_type"] == ptype).astype(int)

    # Tenure: is_freehold (F=Freehold, L=Leasehold)
    result["is_freehold"] = (result["tenure"] == "F").astype(int)

    # New build flag (already boolean, convert to int)
    result["is_new_build"] = result["new_build"].fillna(False).astype(int)

    # Log-transformed price (useful for modeling)
    result["log_price"] = np.log1p(result["price"])

    logger.info(
        "Hedonic features created",
        property_type_cols=len(PROPERTY_TYPES),
        tenure_col=True,
        new_build_col=True,
    )

    return result


def get_hedonic_feature_names() -> list[str]:
    """Get list of hedonic feature column names.

    Returns:
        List of feature column names
    """
    return [
        *[f"property_type_{pt}" for pt in PROPERTY_TYPES],
        "is_freehold",
        "is_new_build",
        "log_price",
    ]
