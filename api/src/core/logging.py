"""Loguru logging configuration with environment-based format."""

import sys

from loguru import logger

from src.core.config import settings


def setup_logging() -> None:
    """Configure Loguru based on environment settings."""
    logger.remove()  # Remove default handler

    if settings.log_format == "json":
        logger.add(
            sys.stdout,
            serialize=True,
            level=settings.log_level,
        )
    else:
        logger.add(
            sys.stdout,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
            level=settings.log_level,
            colorize=True,
        )
