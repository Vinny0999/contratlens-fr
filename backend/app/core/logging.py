import sys
from loguru import logger
from app.core.config import settings


def setup_logging():
    """Configure logging for the application."""
    logger.remove()

    logger.add(
        sys.stdout,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        level="DEBUG" if settings.DEBUG else "INFO",
        diagnose=False,  # Would log the values of variables, and so parts of the contracts
    )

    if settings.LOG_FILE:
        try:
            logger.add(
                settings.LOG_FILE,
                rotation="50 MB",
                retention="10 days",
                level="INFO",
                diagnose=False,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            )
        except OSError as e:
            # Read-only disk on some hosts: the console log is enough
            logger.warning(f"File logging disabled: {e}")

    return logger
