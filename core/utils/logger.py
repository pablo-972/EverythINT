import logging
from pathlib import Path

from config.paths import LOG_FILENAME
from config.settings import LOG_FORMAT, LOGGER_NAME


def setup_logging(*, level: str, log_dir: Path | None = None) -> None:
    """Send project logs to stderr and, if given, to a file in log_dir."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT)
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(
            logging.FileHandler(log_dir / LOG_FILENAME, encoding="utf-8"),
        )

    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Logger under the project root logger, e.g. get_logger(__name__)."""
    if name == LOGGER_NAME or name.startswith(f"{LOGGER_NAME}."):
        return logging.getLogger(name)

    return logging.getLogger(f"{LOGGER_NAME}.{name}")
