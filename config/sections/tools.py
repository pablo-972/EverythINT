from pydantic import Field

from config.exceptions import ConfigError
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
    max_related_names: int = Field(ge=0)
    """A certificate with names of more other domains is shared, as some CDNs
    do, and they are not related."""


class SubfinderSettings(SettingsSection):
    timeout_seconds: int = Field(ge=1)
    """Per source. subfinder takes whole seconds."""

    max_seconds: float = Field(gt=0)
    """The whole search. What it found until then is kept."""


class DnsSettings(SettingsSection):
    """Of every tool that asks DNS: dns and reverse_dns."""

    url: str = Field(pattern="^https://")
    timeout_seconds: float = Field(gt=0)
    max_concurrent: int = Field(ge=1)


class WhoisSettings(SettingsSection):
    timeout_seconds: float = Field(gt=0)
    max_seconds: float = Field(gt=0)
    """The whole lookup: the list of servers, the registry and the
    registrar."""

    closed_registries: list[str]
    """Suffixes, such as es, whose registry only answers whois to the
    addresses it authorized. They are not asked."""


class IpWhoisSettings(SettingsSection):
    max_seconds: float = Field(gt=0)
    """The whole lookup: the list of IANA and the registry."""


class WebSearchSettings(SettingsSection):
    timeout_seconds: float = Field(gt=0)
    """Per page of results, without the time of a captcha."""

    captcha_seconds: float = Field(gt=0)
    """For the user to solve a captcha in the window."""

    wait_seconds: float = Field(ge=0)
    """Between one search and the next."""

    link_seconds: float = Field(ge=0)
    """Before each link of a page, whose addresses Google gives one by
    one."""


class ToolsSettings(SettingsSection):
    """One section per tool."""

    crtsh: CrtshSettings
    subfinder: SubfinderSettings
    dns: DnsSettings
    whois: WhoisSettings
    ip_whois: IpWhoisSettings
    web_search: WebSearchSettings

    def section_of[T: SettingsSection](self, section_type: type[T]) -> T:
        """The section of that class, such as CrtshSettings, whatever its
        name."""
        for name in type(self).model_fields:
            section = getattr(self, name)
            if isinstance(section, section_type):
                return section

        message = f"tools.toml has no section of {section_type.__name__}"
        raise ConfigError(message)
