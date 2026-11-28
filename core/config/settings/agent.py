from pydantic import Field

from core.config.base import SettingsSection


class AgentSettings(SettingsSection):
    max_depth: int = Field(default=2, ge=0)
    """Hops away from the seed entities the agent may explore."""

    relevance_threshold: float = Field(default=0.3, ge=0.0, le=1.0)
    """Frontier entities scored below this are not explored."""

    tool_concurrency: int = Field(default=4, ge=1)
    """Tools that may run at the same time."""

    param_retries: int = Field(default=2, ge=0)
    """Retries when the model produces invalid tool parameters."""


class BudgetSettings(SettingsSection):
    max_tool_calls: int = Field(default=200, ge=1)
    """Tool runs per investigation."""

    max_model_calls: int = Field(default=500, ge=1)
    """Model requests per investigation."""

    max_duration_seconds: float = Field(default=1800.0, gt=0)
    """Wall-clock time per investigation."""

    max_api_credits: int | None = Field(default=None, ge=0)
    """Credits of paid APIs (such as Shodan query credits). None: no cap."""
