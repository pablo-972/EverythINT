import pytest

from config.load import load_settings
from config.sections.tools import ToolsSettings
from core.exceptions import ToolError
from core.tools.run import TOOLS, run_tool


def test_every_tool_has_its_settings() -> None:
    assert set(TOOLS) <= set(ToolsSettings().by_name())


async def test_unknown_tool_is_an_error() -> None:
    with pytest.raises(ToolError, match="unknown tool: nmap"):
        await run_tool("nmap", "example.com", load_settings())


async def test_disabled_tool_does_not_run() -> None:
    settings = load_settings({"tools": {"crtsh": {"enabled": False}}})

    with pytest.raises(ToolError, match="disabled"):
        await run_tool("crtsh", "example.com", settings)
