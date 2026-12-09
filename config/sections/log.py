from enum import StrEnum

from config.sections.base import SettingsSection


LOGGER_NAME = "everythint"
LOG_FILENAME = "evint.log"
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class LogSettings(SettingsSection):
    level: LogLevel
