from pydantic import Field, SecretStr

from config.sections.base import SettingsSection


# [tools.*]
DEFAULT_TOOL_ENABLED = True
# Seconds.
DEFAULT_TOOL_TIMEOUT = 30.0

# [tools.crtsh]
# Seconds. Good answers can take more than 30.
DEFAULT_CRTSH_TIMEOUT = 60.0
# It fails often, for a few seconds at a time.
DEFAULT_CRTSH_RETRIES = 4

# [network]
DEFAULT_USER_AGENT = "EverythINT/0.1"
# Seconds.
DEFAULT_HTTP_TIMEOUT = 30.0

# [network.tor]
DEFAULT_TOR_ENABLED = False
DEFAULT_TOR_PROXY_URL = "socks5://127.0.0.1:9050"


class ToolSettings(SettingsSection):
    enabled: bool = DEFAULT_TOOL_ENABLED
    """Whether the agent may use this tool."""

    timeout_seconds: float = Field(default=DEFAULT_TOOL_TIMEOUT, gt=0)
    """Timeout of one request of the tool."""


class CrtshToolSettings(ToolSettings):
    timeout_seconds: float = Field(default=DEFAULT_CRTSH_TIMEOUT, gt=0)
    """Timeout of one request to crt.sh."""

    retries: int = Field(default=DEFAULT_CRTSH_RETRIES, ge=0)
    """New tries when crt.sh does not answer or is overloaded."""


class ApiKeyToolSettings(ToolSettings):
    api_key: SecretStr | None = None
    """API key. Without it the tool is disabled. Set it from the
    environment."""


class ToolsSettings(SettingsSection):
    crtsh: CrtshToolSettings = CrtshToolSettings()
    """crt.sh: subdomains of a domain, from its certificates."""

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
    enabled: bool = DEFAULT_TOR_ENABLED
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
