from typing import Any, Literal

from pydantic import BaseModel, Field, create_model

from core.ai.loop.context import Context, describe_leads
from core.tools.tool import Tool


CHOOSE_TOOL = """\
Tools:
{tools}
{leads}
Choose the tool to use now. Answer in JSON:
- "reason": one sentence about what is still missing to answer the request.
- "tool": the name of the tool that finds it.
"""


class ToolChoice(BaseModel):
    reason: str = Field(max_length=500)
    tool: str


async def choose_tool(
    context: Context,
    tools: tuple[Tool, ...],
) -> tuple[Tool, str]:
    """The tool the model chooses, and why."""
    by_name = {tool.name: tool for tool in tools}
    tools_text = "\n".join(
        f"- {tool.name}: {tool.description}" for tool in tools
    )
    choice = await context.ask(
        CHOOSE_TOOL.format(tools=tools_text, leads=describe_leads(context)),
        _build_choice_type(list(by_name)),
    )
    return by_name[choice.tool], choice.reason


def _build_choice_type(names: list[str]) -> type[ToolChoice]:
    """ToolChoice with tool limited to these names."""
    # A type built at run time, which mypy cannot check.
    tool_type: Any = Literal[*names]
    return create_model("ToolChoice", __base__=ToolChoice, tool=tool_type)
