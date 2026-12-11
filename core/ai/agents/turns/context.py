from dataclasses import dataclass, field
from typing import Any

from config.sections.ai import AgentSettings
from core.ai.chat import Chat
from core.tools.tool import Params, Tool, ToolResult


@dataclass
class Context:
    """What the phases of a step share: one chat with the model for
    the whole run, the steps so far and the leads it wants to follow."""
    target: str
    settings: AgentSettings
    chat: Chat
    tools: tuple[Tool, ...]
    steps: list[ToolResult] = field(default_factory=list)
    leads: list[str] = field(default_factory=list)

    def has_run(self, tool: Tool, params: Params) -> bool:
        """Whether a step already ran the tool with these parameters, in any
        order."""
        for step in self.steps:
            if step.tool != tool.name:
                continue
            if _sort_lists(step.params) == _sort_lists(params):
                return True

        return False

    def add_leads(self, leads: list[str]) -> None:
        for lead in leads:
            if lead not in self.leads:
                self.leads.append(lead)

    def pending_leads(self) -> list[str]:
        """The leads that no step has used as a parameter yet, and the target
        until every tool has used it."""
        pending = []
        for lead in self.leads:
            if not self._has_used(lead):
                pending.append(lead)

        if self.target not in pending and self.unused_tools():
            pending.insert(0, self.target)

        return pending

    def unused_tools(self) -> list[str]:
        """The tools no step has run on the target yet."""
        unused = []
        for tool in self.tools:
            if not self._has_used(self.target, tool.name):
                unused.append(tool.name)

        return unused

    def _has_used(self, value: str, tool_name: str | None = None) -> bool:
        """Whether a step, of that tool if given, had it as a parameter."""
        for step in self.steps:
            if tool_name is not None and step.tool != tool_name:
                continue
            if value in _param_values(step.params):
                return True

        return False


def _param_values(params: Params) -> list[Any]:
    """Every value, with the items of the lists one by one."""
    values: list[Any] = []
    for param in params.values():
        if isinstance(param, list):
            values += param
        else:
            values.append(param)

    return values


def _sort_lists(params: Params) -> Params:
    """The same params, with their lists sorted, so that the order does not
    count."""
    sorted_params = {}
    for key, value in params.items():
        if isinstance(value, list):
            sorted_params[key] = sorted(value)
        else:
            sorted_params[key] = value

    return sorted_params


def describe_leads(context: Context) -> str:
    """The line of the prompt with the leads still to look into, if any."""
    pending = context.pending_leads()
    if not pending:
        return ""

    # The target also says which tools have not looked at it, or the model
    # takes it for done after one.
    described = []
    unused = context.unused_tools()
    for lead in pending:
        if lead == context.target and unused:
            described.append(f"{lead} (not yet with {', '.join(unused)})")
        else:
            described.append(lead)

    return f"\nStill to look into: {', '.join(described)}\n"
