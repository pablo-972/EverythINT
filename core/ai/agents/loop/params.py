import json

from core.ai.agents.loop.context import Context, describe_leads
from core.tools.base.result import Params
from core.tools.tool import Tool


FILL_PARAMS = """\
You have chosen the tool {tool}: {description}
Because: {reason}
{leads}
Its parameters:
{params}

Answer in JSON with the parameters to use now. For names, only use {target}
and the names in the results, copied exactly.
"""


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
    filled = await context.ask(prompt, tool.params)
    return filled.model_dump()


def _list_params(tool: Tool) -> str:
    properties = tool.params.model_json_schema()["properties"]
    lines = []
    for name, schema in properties.items():
        schema.pop("title", None)
        lines.append(f"- {name}: {tool.param_descriptions[name]}")
        lines.append(f"  {json.dumps(schema)}")

    return "\n".join(lines)
