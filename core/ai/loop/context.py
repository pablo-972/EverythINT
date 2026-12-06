from dataclasses import dataclass, field
from typing import Any

import httpx
from pydantic import BaseModel

from config.sections.tools import ToolsSettings
from core.ai.conversation import Conversation
from core.tools.base.result import Params, ToolResult
from core.tools.tool import Tool


@dataclass
class Context:
    """What the phases of a step share: one conversation with the model for
    the whole run, the steps so far and the leads it wants to follow."""
    target: str
    conversation: Conversation
    client: httpx.AsyncClient
    tools: ToolsSettings
    tool_names: tuple[str, ...]
    steps: list[ToolResult] = field(default_factory=list)
    leads: list[str] = field(default_factory=list)

    async def ask[T: BaseModel](self, prompt: str, output_type: type[T]) -> T:
        return await self.conversation.ask(prompt, output_type)

    def has_run(self, tool: Tool, params: Params) -> bool:
        """Whether a step already ran the tool with these parameters, in any
        order."""
        return any(
            step.tool == tool.name
            and _sort_lists(step.params) == _sort_lists(params)
            for step in self.steps
        )

    def add_leads(self, leads: list[str]) -> None:
        self.leads += [lead for lead in leads if lead not in self.leads]

    def pending_leads(self) -> list[str]:
        """The leads that no step has used as a parameter yet, and the target
        until every tool has used it."""
        pending = [lead for lead in self.leads if not self._has_used(lead)]
        if self.target in pending:
            return pending

        unused_tools = [
            name
            for name in self.tool_names
            if not self._has_used(self.target, name)
        ]
        if unused_tools:
            pending.insert(0, self.target)
        return pending

    def _has_used(self, value: str, tool_name: str | None = None) -> bool:
        """Whether a step, of that tool if given, had it as a parameter."""
        return any(
            value in _param_values(step.params)
            for step in self.steps
            if tool_name in (None, step.tool)
        )


def _param_values(params: Params) -> list[Any]:
    values: list[Any] = []
    for param in params.values():
        values += param if isinstance(param, list) else [param]

    return values


def _sort_lists(params: Params) -> Params:
    return {
        key: sorted(value) if isinstance(value, list) else value
        for key, value in params.items()
    }


def describe_leads(context: Context) -> str:
    """The line of the prompt with the leads still to look into, if any."""
    pending = context.pending_leads()
    if not pending:
        return ""

    return f"\nStill to look into: {', '.join(pending)}\n"
