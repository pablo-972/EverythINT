import json
from typing import Any, Literal

from pydantic import BaseModel, Field, create_model

from core.ai.agents.turns.context import Context, describe_leads
from core.models.results import Params
from core.tools.tool import Tool


CHOOSE_TOOL = """\
The user asked: {request}

Tools:
{tools}
{leads}{repeated}
Choose the tool to use now. Answer in JSON:
- "parts": each thing the request asks for, in a few words, and whether the
  results so far answer it. Nothing that the request does not ask for.
- "tool": the name of the tool that finds a part without an answer, or "done"
  if every part has one.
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


class Part(BaseModel):
    """One of the things the request asks for."""

    part: str
    is_answered: bool


class ToolChoice(BaseModel):
    # Before the tool, so that the model thinks before it chooses.
    parts: list[Part] = Field(min_length=1)
    tool: str


async def choose_tool(
    context: Context,
    request: str,
    repeated: str | None = None,
) -> tuple[Tool | None, str]:
    """The tool the model chooses, or None when it is done, and why.
    repeated is the tool it ran again with the same parameters in the last
    turn, if it did."""
    # What a model knows is not an answer: some tool has to look first.
    can_stop = bool(context.findings)
    by_name = _list_choices(context, repeated)
    tools_text = "\n".join(
        f"- {tool.name}: {tool.description}" for tool in by_name.values()
    )
    repeated_text = REPEATED.format(tool=repeated) if repeated else ""
    prompt = CHOOSE_TOOL.format(
        request=request,
        tools=tools_text,
        leads=describe_leads(context),
        repeated=repeated_text,
    )
    choice_type = _build_choice_type(list(by_name), can_stop=can_stop)
    choice = await context.chat.ask(prompt, choice_type)

    missing = []
    for part in choice.parts:
        if not part.is_answered or not can_stop:
            missing.append(part.part)

    if not missing:
        return None, "every part of the request is answered"
    reason = f"missing: {', '.join(missing)}"
    if choice.tool == DONE:
        return None, reason

    return by_name[choice.tool], reason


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


def _list_choices(context: Context, repeated: str | None) -> dict[str, Tool]:
    """The tools by name, without the repeated one if there is another: small
    models see what is missing, but choose the same tool again."""
    choices = {}
    for tool in context.tools:
        if tool.name != repeated or len(context.tools) == 1:
            choices[tool.name] = tool

    return choices


def _build_choice_type(
    names: list[str],
    *,
    can_stop: bool,
) -> type[ToolChoice]:
    """ToolChoice with tool limited to these names, and done if it can
    stop."""
    options = list(names)
    if can_stop:
        options.append(DONE)

    # A type built at run time, which mypy cannot check.
    tool_type: Any = Literal[*options]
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
