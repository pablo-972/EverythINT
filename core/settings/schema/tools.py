from pydantic import Field, SecretStr

from config.tools import (
    DEFAULT_HTTP_TIMEOUT,
    DEFAULT_TOOL_TIMEOUT,
    DEFAULT_TOR_PROXY_URL,
    DEFAULT_USER_AGENT,
)
from core.settings.base import SettingsSection


class ToolSettings(SettingsSection):
    enabled: bool = True
    """Whether the agent may use this tool."""

    timeout_seconds: float = Field(default=DEFAULT_TOOL_TIMEOUT, gt=0)
    """Timeout of one run of the tool."""


class ApiKeyToolSettings(ToolSettings):
    api_key: SecretStr | None = None
    """API key. Without it the tool is disabled. Set it from the
    environment."""


class ToolsSettings(SettingsSection):
    dns: ToolSettings = ToolSettings()
    """DNS records of a domain."""

    whois: ToolSettings = ToolSettings()
    """WHOIS / RDAP registration data."""

    hibp: ApiKeyToolSettings = ApiKeyToolSettings()
    """Have I Been Pwned: breach exposure of an email or domain."""

    shodan: ApiKeyToolSettings = ApiKeyToolSettings()
    """Shodan: exposed services of an IP or domain."""

    def by_name(self) -> dict[str, ToolSettings]:
        return {name: getattr(self, name) for name in type(self).model_fields}


class TorSettings(SettingsSection):
    enabled: bool = False
    """Route tool traffic through Tor."""

    proxy_url: str = DEFAULT_TOR_PROXY_URL
    """SOCKS proxy of the Tor client."""


class NetworkSettings(SettingsSection):
    user_agent: str = DEFAULT_USER_AGENT
    """User-Agent header of HTTP requests made by tools."""

    timeout_seconds: float = Field(default=DEFAULT_HTTP_TIMEOUT, gt=0)
    """Default timeout of HTTP requests made by tools."""

    tor: TorSettings = TorSettings()
    """Tor routing."""
