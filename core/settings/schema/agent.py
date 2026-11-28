from pydantic import Field

from config.agent import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_MAX_DURATION,
    DEFAULT_MAX_MODEL_CALLS,
    DEFAULT_MAX_TOOL_CALLS,
    DEFAULT_PARAM_RETRIES,
    DEFAULT_RELEVANCE_THRESHOLD,
    DEFAULT_TOOL_CONCURRENCY,
)
from core.settings.base import SettingsSection


class AgentSettings(SettingsSection):
    max_depth: int = Field(default=DEFAULT_MAX_DEPTH, ge=0)
    """Hops away from the seed entities the agent may explore."""

    relevance_threshold: float = Field(
        default=DEFAULT_RELEVANCE_THRESHOLD,
        ge=0.0,
        le=1.0,
    )
    """Frontier entities scored below this are not explored."""

    tool_concurrency: int = Field(default=DEFAULT_TOOL_CONCURRENCY, ge=1)
    """Tools that may run at the same time."""

    param_retries: int = Field(default=DEFAULT_PARAM_RETRIES, ge=0)
    """Retries when the model produces invalid tool parameters."""


class BudgetSettings(SettingsSection):
    max_tool_calls: int = Field(default=DEFAULT_MAX_TOOL_CALLS, ge=1)
    """Tool runs per investigation."""

    max_model_calls: int = Field(default=DEFAULT_MAX_MODEL_CALLS, ge=1)
    """Model requests per investigation."""

    max_duration_seconds: float = Field(default=DEFAULT_MAX_DURATION, gt=0)
    """Wall-clock time per investigation."""

    max_api_credits: int | None = Field(default=None, ge=0)
    """Credits of paid APIs (such as Shodan query credits). None: no cap."""
