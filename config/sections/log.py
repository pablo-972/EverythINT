from typing import Final, Literal

from config.sections.base import SettingsSection


LOGGER_NAME = "everythint"
LOG_FILENAME = "evint.log"
LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"

# Final: otherwise mypy sees any str.
DEFAULT_LEVEL: Final = "INFO"


class LogSettings(SettingsSection):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = DEFAULT_LEVEL
