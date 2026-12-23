import logging
from pathlib import Path

from config.sections.log import LOG_FILENAME, LOG_FORMAT, LOGGER_NAME


def setup_logging(
    *,
    level: str,
    log_dir: Path | None = None,
    screen: logging.Handler | None = None,
) -> None:
    """screen is how the interface shows the logs, with its own format: a
    plain one if None."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT)
    if screen is None:
        screen = logging.StreamHandler()
        screen.setFormatter(formatter)
    handlers = [screen]

    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        file = logging.FileHandler(log_dir / LOG_FILENAME, encoding="utf-8")
        file.setFormatter(formatter)
        handlers.append(file)

    for handler in handlers:
        logger.addHandler(handler)


def get_logger(name: str) -> logging.Logger:
    """The logger of a module, under the one of EvINT."""
    return logging.getLogger(f"{LOGGER_NAME}.{name}")
