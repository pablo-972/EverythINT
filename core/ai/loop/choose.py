from pydantic import BaseModel, Field, field_validator

from core.ai.loop.context import Context
from core.tools.tool import Tool


CHOOSE_TOOL = """\
Tools:
{tools}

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
        CHOOSE_TOOL.format(tools=tools_text),
        _build_choice_type(list(by_name)),
    )
    return by_name[choice.tool], choice.reason


def _build_choice_type(names: list[str]) -> type[ToolChoice]:
    class NextTool(ToolChoice):
        tool: str = Field(json_schema_extra={"enum": [*names]})

        @field_validator("tool")
        @classmethod
        def check_tool(cls, value: str) -> str:
            if value not in names:
                raise ValueError(f"must be one of: {', '.join(names)}")

            return value

    return NextTool
