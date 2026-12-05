import json

from core.ai.loop.context import Context
from core.tools.tool import Params, Tool, ToolResult
from core.utils.logger import get_logger


logger = get_logger(__name__)


def is_repeated(context: Context, tool: Tool, params: Params) -> bool:
    return any(
        step.tool == tool.name and step.params == params
        for step in context.steps
    )


async def execute_tool(context: Context, tool: Tool, params: Params) -> None:
    """Run the tool, unless it goes outside the target, and keep its result."""
    logger.info("running %s %s", tool.name, json.dumps(params))

    if tool.is_inside(params, context.target):
        result = await tool.run(params)
    else:
        logger.warning("not run: it goes outside of %s", context.target)
        result = ToolResult(
            tool=tool.name,
            params=params,
            error=f"not run, it goes outside of {context.target}",
        )

    context.steps.append(result)
