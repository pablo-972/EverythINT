from typing import Final, Literal

from config.sections.base import SettingsSection


# [log]
# Final keeps the literal type, so it matches LogLevel.
DEFAULT_LOG_LEVEL: Final = "INFO"


LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class LogSettings(SettingsSection):
    level: LogLevel = DEFAULT_LOG_LEVEL
    """Minimum level of the lines written to stderr and the log file."""
