from typing import Any

from pydantic import Field, SecretStr, field_validator

from config.sections.base import SettingsSection


class ModelSettings(SettingsSection):
    name: str
    temperature: float = Field(ge=0.0, le=2.0)
    seed: int
    max_tokens: int = Field(gt=0)
    retries: int = Field(ge=0)
    options: dict[str, Any]

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        provider, _, model = value.partition("/")
        if not provider or not model:
            raise ValueError('must be "<provider>/<model>"')

        return value

    @property
    def provider(self) -> str:
        return self.name.partition("/")[0]


class AgentSettings(ModelSettings):
    """The model of an agent, and how it works."""
    max_steps: int = Field(ge=1)
    """Tools it may run before it has to answer."""


class ProviderSettings(SettingsSection):
    api_base: str | None = None
    api_key: SecretStr | None = None
    timeout_seconds: float | None = Field(default=None, gt=0)
    """None: the one of LiteLLM."""
