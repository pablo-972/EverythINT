import json
from typing import Any, Literal

from pydantic import BaseModel, Field, create_model

from core.ai.agents.turns.context import Context, describe_leads
from core.tools.models import Params
from core.tools.tool import Tool


CHOOSE_TOOL = """\
Tools:
{tools}
{leads}{repeated}
Choose the tool to use now. Answer in JSON:
- "reason": one sentence about what is still missing to answer the request.
- "tool": the name of the tool that finds it, or "done" if the results so
  far already answer the request.
"""

DONE = "done"


REPEATED = """
You already ran {tool} with those parameters. Choose another tool, or other
parameters.
"""


FILL_PARAMS = """\
You have chosen the tool {tool}: {description}
Because: {reason}
{leads}
Its parameters:
{params}

Answer in JSON with the parameters to use now. For names, only use {target}
and the names in the results, copied exactly.
"""


class ToolChoice(BaseModel):
    reason: str = Field(max_length=500)
    tool: str


async def choose_tool(
    context: Context,
    repeated: str | None = None,
) -> tuple[Tool | None, str]:
    """The tool the model chooses, or None when it is done, and why.
    repeated is the tool it ran again with the same parameters in the last
    turn, if it did."""
    by_name = {tool.name: tool for tool in context.tools}
    tools_text = "\n".join(
        f"- {tool.name}: {tool.description}" for tool in context.tools
    )
    repeated_text = REPEATED.format(tool=repeated) if repeated else ""
    prompt = CHOOSE_TOOL.format(
        tools=tools_text,
        leads=describe_leads(context),
        repeated=repeated_text,
    )
    choice = await context.chat.ask(prompt, _build_choice_type(list(by_name)))
    if choice.tool == DONE:
        return None, choice.reason

    return by_name[choice.tool], choice.reason


async def fill_params(context: Context, tool: Tool, reason: str) -> Params:
    """The parameters of the tool, as the model fills them, validated."""
    prompt = FILL_PARAMS.format(
        tool=tool.name,
        description=tool.description,
        reason=reason,
        leads=describe_leads(context),
        params=_list_params(tool),
        target=context.target,
    )
    filled = await context.chat.ask(prompt, tool.params)
    return filled.model_dump()


def _build_choice_type(names: list[str]) -> type[ToolChoice]:
    """ToolChoice with tool limited to these names, or done."""
    # A type built at run time, which mypy cannot check.
    tool_type: Any = Literal[*names, DONE]
    return create_model("ToolChoice", __base__=ToolChoice, tool=tool_type)


def _list_params(tool: Tool) -> str:
    properties = tool.params.model_json_schema()["properties"]
    lines = []
    for name, schema in properties.items():
        schema.pop("title", None)
        description = schema.pop("description", "")
        lines.append(f"- {name}: {description}")
        lines.append(f"  {json.dumps(schema)}")

    return "\n".join(lines)
