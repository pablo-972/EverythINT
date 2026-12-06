import json

from core.ai.agents.loop.context import Context
from core.tools.base.result import Params, ToolResult
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


async def execute_tool(
    context: Context,
    tool: Tool,
    params: Params,
) -> ToolResult:
    logger.info("running %s %s", tool.name, json.dumps(params))
    return await tool.run(params, context.client, context.tools)
