import logging
import os
from typing import Optional


_LOGGER_NAME = "electron_detector"
_LOG_FILE_NAME = "log.txt"


def _get_log_file_path() -> str:
    """
    Determine the path to the log file.

    Currently this is simply `log.txt` in the current working directory
    where the script is executed.
    """
    return os.path.abspath(_LOG_FILE_NAME)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a configured logger instance.

    The first call configures a file handler that writes to log.txt with
    timestamps and log levels. Subsequent calls reuse the same configuration.
    """
    logger_name = name or _LOGGER_NAME
    logger = logging.getLogger(logger_name)

    if not logger.handlers:
        logger.setLevel(logging.INFO)

        log_file_path = _get_log_file_path()
        file_handler = logging.FileHandler(log_file_path, encoding="utf-8")
        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # Avoid duplicate propagation to the root logger by default.
        logger.propagate = False

    return logger


