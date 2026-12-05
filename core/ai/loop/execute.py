import json

from core.ai.loop.context import Context
from core.tools.base.result import Params, ToolResult
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


async def execute_tool(
    context: Context,
    tool: Tool,
    params: Params,
) -> ToolResult:
    """Run the tool, unless it goes outside the target."""
    target = context.target
    logger.info("running %s %s", tool.name, json.dumps(params))

    if not tool.is_inside(params, target):
        logger.warning("not run: it goes outside of %s", target)
        return ToolResult(
            tool=tool.name,
            params=params,
            error=f"not run, it goes outside of {target}",
        )

    return await tool.run(params, context.client, context.tools)
