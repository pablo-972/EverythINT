from typing import Any

from pydantic import Field, SecretStr, field_validator

from config.sections.base import SettingsSection
from core.exceptions import ConfigError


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


class AgentsSettings(SettingsSection):
    domains: ModelSettings

    def get_model(self, name: str) -> ModelSettings:
        if name not in type(self).model_fields:
            raise ConfigError(f"ai.toml has no [agents.{name}]")

        model: ModelSettings = getattr(self, name)
        return model


class ProviderSettings(SettingsSection):
    api_base: str | None = None
    api_key: SecretStr | None = None
    timeout_seconds: float | None = Field(default=None, gt=0)
    """None: the one of LiteLLM."""
