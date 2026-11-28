from pydantic import Field, HttpUrl, SecretStr

from config.ai import (
    DEFAULT_OLLAMA_BASE_URL,
    DEFAULT_PROVIDER,
    DEFAULT_PROVIDER_MAX_RETRIES,
    DEFAULT_PROVIDER_TIMEOUT,
    DEFAULT_REPORT_MODEL,
    DEFAULT_SLM_MODEL,
    DEFAULT_TEMPERATURE,
)
from core.settings.base import SettingsSection


class ProviderSettings(SettingsSection):
    base_url: HttpUrl
    """Base URL of an OpenAI-compatible API, including /v1."""

    api_key: SecretStr | None = None
    """API key, if the provider needs one. Set it from the environment."""

    timeout_seconds: float = Field(default=DEFAULT_PROVIDER_TIMEOUT, gt=0)
    """Timeout of one request to the provider."""

    max_retries: int = Field(default=DEFAULT_PROVIDER_MAX_RETRIES, ge=0)
    """Retries after a network error or a 5xx answer."""


class ModelRoleSettings(SettingsSection):
    provider: str = DEFAULT_PROVIDER
    """Name of a provider defined under [providers]."""

    model: str
    """Model name as the provider knows it."""

    temperature: float = Field(default=DEFAULT_TEMPERATURE, ge=0.0, le=2.0)
    """Sampling temperature. 0 keeps structured output stable."""

    max_tokens: int | None = Field(default=None, gt=0)
    """Upper bound of generated tokens. None leaves it to the provider."""


class ModelsSettings(SettingsSection):
    intake: ModelRoleSettings = ModelRoleSettings(model=DEFAULT_SLM_MODEL)
    """Turns the user prompt into seeds, objective and scope."""

    selector: ModelRoleSettings = ModelRoleSettings(model=DEFAULT_SLM_MODEL)
    """Chooses the tools to run on an entity."""

    params: ModelRoleSettings = ModelRoleSettings(model=DEFAULT_SLM_MODEL)
    """Fills the JSON parameters of a chosen tool."""

    extractor: ModelRoleSettings = ModelRoleSettings(model=DEFAULT_SLM_MODEL)
    """Extracts entities and relations from unstructured results."""

    report: ModelRoleSettings = ModelRoleSettings(model=DEFAULT_REPORT_MODEL)
    """Writes the final report from graph data."""

    def roles(self) -> dict[str, ModelRoleSettings]:
        return {name: getattr(self, name) for name in type(self).model_fields}


def build_default_providers() -> dict[str, ProviderSettings]:
    """Providers used when the config defines none: a local Ollama."""
    return {
        DEFAULT_PROVIDER: ProviderSettings(
            base_url=HttpUrl(DEFAULT_OLLAMA_BASE_URL),
        ),
    }
