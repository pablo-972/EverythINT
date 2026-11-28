import logging
from pathlib import Path

from core.config.paths import LOG_FILE_NAME


# Format of log lines
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
ROOT_LOGGER_NAME = "everythint"


def setup_logging(*, level: str, log_dir: Path | None = None) -> None:
    """Send project logs to stderr and, if given, to a file in log_dir."""
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT)
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(
            logging.FileHandler(log_dir / LOG_FILE_NAME, encoding="utf-8"),
        )

    for handler in handlers:
        handler.setFormatter(formatter)
        logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """Logger under the project root logger, e.g. get_logger(__name__)."""
    if name == ROOT_LOGGER_NAME or name.startswith(f"{ROOT_LOGGER_NAME}."):
        return logging.getLogger(name)

    return logging.getLogger(f"{ROOT_LOGGER_NAME}.{name}")
