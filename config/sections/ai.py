from typing import Any

from pydantic import Field, SecretStr, field_validator

from config.sections.base import SettingsSection


# [model]
DEFAULT_MODEL = "ollama_chat/qwen2.5:3b"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_SEED = 42
DEFAULT_MAX_TOKENS = 1024
DEFAULT_ANSWER_RETRIES = 2

# [providers.*]
# Seconds.
DEFAULT_PROVIDER_TIMEOUT = 120.0
# Providers that exist without being in ai.toml.
DEFAULT_PROVIDERS: dict[str, dict[str, Any]] = {
    "ollama_chat": {
        "api_base": "http://localhost:11434",
        "options": {
            # Ollama silently cuts what does not fit in the context.
            "num_ctx": 8192,
            # Thinking can use up max_tokens and leave the answer empty.
            "think": False,
        },
    },
}

# [investigation]
DEFAULT_MAX_DEPTH = 2
DEFAULT_RELEVANCE_THRESHOLD = 0.3
DEFAULT_TOOL_CONCURRENCY = 4

# [budget]
DEFAULT_MAX_TOOL_CALLS = 200
DEFAULT_MAX_MODEL_CALLS = 500
# Seconds.
DEFAULT_MAX_DURATION = 1800.0


class ModelSettings(SettingsSection):
    name: str = DEFAULT_MODEL
    """LiteLLM name of the model: "<provider>/<model>"."""

    temperature: float = Field(default=DEFAULT_TEMPERATURE, ge=0.0, le=2.0)
    """Sampling temperature. 0 keeps the answers stable."""

    seed: int = DEFAULT_SEED
    """Makes runs repeatable, where the provider supports it."""

    max_tokens: int = Field(default=DEFAULT_MAX_TOKENS, gt=0)
    """Upper bound of generated tokens per answer."""

    retries: int = Field(default=DEFAULT_ANSWER_RETRIES, ge=0)
    """New attempts after an answer that does not follow the JSON schema."""

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        provider, _, model = value.partition("/")
        if not provider or not model:
            raise ValueError('must be "<provider>/<model>"')

        return value

    @property
    def provider(self) -> str:
        """The [providers.*] section this model uses."""
        return self.name.partition("/")[0]


class ProviderSettings(SettingsSection):
    api_base: str | None = None
    """Base URL of the provider. None: the one LiteLLM knows."""

    api_key: SecretStr | None = None
    """API key, if the provider needs one. Set it from the environment."""

    timeout_seconds: float = Field(default=DEFAULT_PROVIDER_TIMEOUT, gt=0)
    """Timeout of one request to the provider."""

    options: dict[str, Any] = Field(default_factory=dict)
    """Parameters only this provider understands, sent as they are."""


class InvestigationSettings(SettingsSection):
    max_depth: int = Field(default=DEFAULT_MAX_DEPTH, ge=0)
    """Hops away from the seed entities that may be explored."""

    relevance_threshold: float = Field(
        default=DEFAULT_RELEVANCE_THRESHOLD,
        ge=0.0,
        le=1.0,
    )
    """Frontier entities scored below this are not explored."""

    tool_concurrency: int = Field(default=DEFAULT_TOOL_CONCURRENCY, ge=1)
    """Tools that may run at the same time."""


class BudgetSettings(SettingsSection):
    max_tool_calls: int = Field(default=DEFAULT_MAX_TOOL_CALLS, ge=1)
    """Tool runs per investigation."""

    max_model_calls: int = Field(default=DEFAULT_MAX_MODEL_CALLS, ge=1)
    """Model requests per investigation."""

    max_duration_seconds: float = Field(default=DEFAULT_MAX_DURATION, gt=0)
    """Wall-clock time per investigation."""

    max_api_credits: int | None = Field(default=None, ge=0)
    """Credits of paid APIs (such as Shodan query credits). None: no cap."""
