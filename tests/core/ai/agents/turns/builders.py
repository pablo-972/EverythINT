from typing import Any, cast

from core.ai.agents.turns.context import Context
from core.ai.chat import Chat
from core.models.findings import Finding
from core.models.results import Item, ToolResult
from core.tools.tool import tool
from tests.support.builders import make_agent_settings
from tests.support.fakes import FakeChat


@tool
async def lookup(names: list[str]) -> list[Item]:
    """Looks up names.

    Args:
        names: The names.
    """
    return []


@tool
async def register(domain: str) -> list[Item]:
    """Finds who registered a domain.

    Args:
        domain: The domain.
    """
    return []


def make_context(
    chat: FakeChat | None = None,
    *,
    results: list[ToolResult] | None = None,
    leads: list[str] | None = None,
    **settings: Any,
) -> Context:
    """Of an agent on example.com with the tools lookup and register."""
    return Context(
        target="example.com",
        settings=make_agent_settings(**settings),
        chat=cast(Chat, chat or FakeChat()),
        tools=(lookup, register),
        findings=[Finding(result=result) for result in results or []],
        leads=leads or [],
    )
