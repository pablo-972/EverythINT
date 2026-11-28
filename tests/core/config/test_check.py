from typing import Any

from core.config.check import ToolState, check_tools
from core.config.sources import load_settings


def tool_states(**overrides: Any) -> dict[str, ToolState]:
    settings = load_settings(env_file=None, overrides=overrides)
    return {status.name: status.state for status in check_tools(settings)}


def test_tools_without_api_key_are_reported_missing() -> None:
    states = tool_states()

    assert states["dns"] is ToolState.READY
    assert states["shodan"] is ToolState.MISSING_API_KEY


def test_tool_with_api_key_is_ready() -> None:
    states = tool_states(tools={"shodan": {"api_key": "abc"}})

    assert states["shodan"] is ToolState.READY


def test_disabled_tool_is_reported_disabled() -> None:
    states = tool_states(tools={"dns": {"enabled": False}})

    assert states["dns"] is ToolState.DISABLED


def test_missing_key_hint_names_the_environment_variable() -> None:
    settings = load_settings(env_file=None)
    hints = {status.name: status.hint for status in check_tools(settings)}

    assert hints["hibp"] == "set EVINT_TOOLS__HIBP__API_KEY"
