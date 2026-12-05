from pydantic import Field

from config.sections.base import SettingsSection


class NetworkSettings(SettingsSection):
    user_agent: str


class CrtshSettings(SettingsSection):
    url: str = Field(pattern="^https://")
    timeout_seconds: float = Field(gt=0)
    max_seconds: float = Field(gt=0)
    """The whole search, with its tries."""
    
    tries: int = Field(ge=1)
    wait_seconds: float = Field(ge=0)


class DnsSettings(SettingsSection):
    url: str = Field(pattern="^https://")
    timeout_seconds: float = Field(gt=0)
    max_concurrent: int = Field(ge=1)


class ToolsSettings(SettingsSection):
    """One section per tool, named like it."""
    crtsh: CrtshSettings
    dns: DnsSettings
