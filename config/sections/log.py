from typing import Final, Literal

from config.sections.base import SettingsSection


LOGGER_NAME = "everythint"
LOG_FILENAME = "evint.log"
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Final: otherwise mypy sees a str, not a LogLevel.
DEFAULT_LOG_LEVEL: Final = "INFO"


LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class LogSettings(SettingsSection):
    level: LogLevel = DEFAULT_LOG_LEVEL
