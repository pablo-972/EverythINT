from typing import Any

from pydantic import Field, SecretStr, field_validator

from config.sections.base import SettingsSection


# Models
DEFAULT_TEMPERATURE = 0.0
DEFAULT_SEED = 42
DEFAULT_MAX_TOKENS = 1024
DEFAULT_ANSWER_RETRIES = 2

# Providers
DEFAULT_PROVIDER_TIMEOUT = 120.0
DEFAULT_PROVIDERS: dict[str, dict[str, Any]] = {
    "ollama_chat": {
        "api_base": "http://localhost:11434",
    },
}

# Sent after an invalid answer.
RETRY_INSTRUCTION = (
    "Your answer is not valid:\n{errors}\n"
    "Answer again, following the JSON schema."
)


class ModelSettings(SettingsSection):
    name: str
    """LiteLLM name: <provider>/<model>."""

    temperature: float = Field(default=DEFAULT_TEMPERATURE, ge=0.0, le=2.0)
    seed: int = DEFAULT_SEED
    max_tokens: int = Field(default=DEFAULT_MAX_TOKENS, gt=0)
    retries: int = Field(default=DEFAULT_ANSWER_RETRIES, ge=0)
    """New tries after an invalid answer."""

    options: dict[str, Any] = Field(default_factory=dict)
    """Sent to the provider as they are. Ollama needs num_ctx, or it silently
    cuts long prompts, and think = false, or the answer may be empty."""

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


class ProviderSettings(SettingsSection):
    api_base: str | None = None
    """None: the one LiteLLM knows."""

    api_key: SecretStr | None = None
    timeout_seconds: float = Field(default=DEFAULT_PROVIDER_TIMEOUT, gt=0)
