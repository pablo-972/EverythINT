from dataclasses import dataclass
from enum import StrEnum

from config.project import ENV_NESTED_DELIMITER, ENV_PREFIX
from config.sections.tools import ApiKeyToolSettings, ToolSettings
from config.settings import Settings


class ToolState(StrEnum):
    READY = "ready"
    DISABLED = "disabled"
    MISSING_API_KEY = "missing api key"


@dataclass(frozen=True)
class ToolStatus:
    name: str
    state: ToolState
    hint: str | None = None


def check_tools(settings: Settings) -> list[ToolStatus]:
    """Report which tools the agent can use with these settings."""
    return [
        check_tool(name, tool)
        for name, tool in settings.tools.by_name().items()
    ]


def check_tool(name: str, tool: ToolSettings) -> ToolStatus:
    """Report whether one tool can be used, and what it lacks."""
    if not tool.enabled:
        return ToolStatus(name=name, state=ToolState.DISABLED)

    if isinstance(tool, ApiKeyToolSettings) and tool.api_key is None:
        return ToolStatus(
            name=name,
            state=ToolState.MISSING_API_KEY,
            hint=f"set {_api_key_env_var(name)}",
        )

    return ToolStatus(name=name, state=ToolState.READY)


def _api_key_env_var(tool_name: str) -> str:
    parts = ("TOOLS", tool_name.upper(), "API_KEY")
    return ENV_PREFIX + ENV_NESTED_DELIMITER.join(parts)
