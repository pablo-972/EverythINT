from pydantic import Field

from config.sections.base import SettingsSection


class CacheSettings(SettingsSection):
    max_age_hours: float = Field(ge=0)
    """How long a result of a tool is used again instead of running it. 0
    turns the cache off."""
