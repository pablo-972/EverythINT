import json
from dataclasses import dataclass, field
from typing import Any

from config.sections.ai import AgentSettings
from core.ai.chat import Chat
from core.models.findings import Finding
from core.models.results import Params, ToolResult
from core.tools.tool import Tool
from core.utils.lists import sort_lists, unique
from core.utils.text import clean_line


@dataclass
class Context:
    """What the phases of a step share: one chat with the model for
    the whole run, the findings so far, also the remembered ones, and the
    leads it wants to follow."""

    target: str
    settings: AgentSettings
    chat: Chat
    tools: tuple[Tool, ...]
    findings: list[Finding] = field(default_factory=list)
    leads: list[str] = field(default_factory=list)

    def has_run(self, tool: Tool, params: Params) -> bool:
        """Whether the tool already ran with these parameters, in any
        order."""
        wanted = sort_lists(params)
        for finding in self.findings:
            result = finding.result
            if result.tool != tool.name:
                continue
            if sort_lists(result.params) == wanted:
                return True

        return False

    def add_leads(self, leads: list[str]) -> None:
        self.leads = unique(self.leads + leads)

    def pending_leads(self) -> list[str]:
        """The leads that no tool has taken as a parameter yet, and the target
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
        """Whether a tool had it as a parameter."""
        return any(
            value in _param_values(finding.result.params)
            for finding in self.findings
        )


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

    names = clean_line(", ".join(pending))
    return f"\nStill to look into: {names}\n"


def describe_result(result: ToolResult, settings: AgentSettings) -> list[str]:
    """A run of a tool as the model sees it: the tool and its parameters,
    then one line per result."""
    max_lines = settings.max_result_lines

    lines = [f"{result.tool} {json.dumps(result.params)}"]
    for item in result.results[:max_lines]:
        name = clean_line(item.name)
        value = clean_line(item.value)
        lines.append(f"  {name} {item.type} {value}")

    if len(result.results) > max_lines:
        lines.append(f"  and {len(result.results) - max_lines} more")
    if result.error:
        lines.append(f"  failed: {clean_line(result.error)}")
    if not result.results and not result.error:
        lines.append("  nothing found")

    return lines
