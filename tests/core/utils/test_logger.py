import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from config.sections.log import LOG_FILENAME, LOGGER_NAME
from core.utils.logger import get_logger, setup_logging


@pytest.fixture(autouse=True)
def restore_logger() -> Iterator[None]:
    logger = logging.getLogger(LOGGER_NAME)
    yield
    for handler in logger.handlers:
        handler.close()
    logger.handlers.clear()
    logger.propagate = True
    logger.setLevel(logging.NOTSET)


class TestSetupLogging:
    def test_writes_to_the_file_from_its_level(self, tmp_path: Path) -> None:
        # Arrange
        folder = tmp_path / "logs"
        setup_logging(level="WARNING", log_dir=folder)
        logger = get_logger("core.test")

        # Act
        logger.info("hidden")
        logger.warning("shown")

        # Assert
        text = (folder / LOG_FILENAME).read_text(encoding="utf-8")
        assert "shown" in text
        assert "hidden" not in text

    def test_does_not_repeat_the_handlers(self) -> None:
        # Arrange
        setup_logging(level="INFO")

        # Act
        setup_logging(level="INFO")

        # Assert
        assert len(logging.getLogger(LOGGER_NAME).handlers) == 1


class TestGetLogger:
    def test_is_under_the_logger_of_evint(self) -> None:
        # Act
        logger = get_logger("core.test")

        # Assert
        assert logger.name == f"{LOGGER_NAME}.core.test"
