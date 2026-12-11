from typing import Any

from pydantic import Field, SecretStr, field_validator

from config.sections.base import SettingsSection


class ModelSettings(SettingsSection):
    name: str
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    """None: not sent, for providers that do not take it."""

    seed: int | None = None
    max_tokens: int = Field(gt=0)
    retries: int = Field(ge=0)
    options: dict[str, Any] = Field(default_factory=dict)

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
    """Turns it may take, a repeated one too: each runs a tool at most."""

    max_leads: int = Field(ge=0)
    """Names from the results of a step it may follow."""

    max_result_lines: int = Field(ge=1)
    """Results of a step the model sees. The rest are only counted."""

    max_value_length: int = Field(ge=1)
    """Characters of each result the model sees."""


class PlannerSettings(ModelSettings):
    """The model of the planner, and how it works."""
    max_tasks: int = Field(ge=1)
    """Agents it may launch in one round."""

    max_rounds: int = Field(ge=1)
    """Rounds of tasks: after the first, only for what is missing."""


class ProviderSettings(SettingsSection):
    api_base: str | None = None
    api_key: SecretStr | None = None
    timeout_seconds: float | None = Field(default=None, gt=0)
    """None: the one of LiteLLM."""
