import json
from dataclasses import dataclass, field
from typing import Any

from config.sections.ai import AgentSettings
from core.ai.chat import Chat
from core.tools.tool import Params, Tool, ToolResult, sort_lists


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
            if sort_lists(step.params) == sort_lists(params):
                return True

        return False

    def add_leads(self, leads: list[str]) -> None:
        for lead in leads:
            if lead not in self.leads:
                self.leads.append(lead)

    def pending_leads(self) -> list[str]:
        """The leads that no step has used as a parameter yet, and the target
        until one has. Which tools look at it is for the model to choose:
        not every request needs all of them."""
        pending = []
        for lead in self.leads:
            if not self._has_used(lead):
                pending.append(lead)

        if self.target not in pending and not self._has_used(self.target):
            pending.insert(0, self.target)

        return pending

    def _has_used(self, value: str) -> bool:
        """Whether a step had it as a parameter."""
        return any(value in _param_values(step.params) for step in self.steps)


def _param_values(params: Params) -> list[Any]:
    """Every value, with the items of the lists one by one."""
    values: list[Any] = []
    for param in params.values():
        if isinstance(param, list):
            values += param
        else:
            values.append(param)

    return values


def describe_leads(context: Context) -> str:
    """The line of the prompt with the leads still to look into, if any."""
    pending = context.pending_leads()
    if not pending:
        return ""

    return f"\nStill to look into: {', '.join(pending)}\n"


def describe_result(result: ToolResult, settings: AgentSettings) -> list[str]:
    """A run of a tool as the model sees it: the tool and its parameters,
    then one line per result."""
    max_lines = settings.max_result_lines
    max_length = settings.max_value_length

    lines = [f"{result.tool} {json.dumps(result.params)}"]
    for item in result.results[:max_lines]:
        name = clean_line(item.name, max_length)
        value = clean_line(item.value, max_length)
        lines.append(f"  {name} {item.type} {value}")

    if len(result.results) > max_lines:
        lines.append(f"  and {len(result.results) - max_lines} more")
    if result.error:
        lines.append(f"  failed: {clean_line(result.error, max_length)}")
    if not result.results and not result.error:
        lines.append("  nothing found")

    return lines


def clean_line(text: str, max_length: int | None = None) -> str:
    """One line that cannot close a block of the prompt, cut at max_length
    if given."""
    line = " ".join(text.split()).replace("<", " ").replace(">", " ")
    if max_length is None:
        return line

    return line[:max_length]
