from collections.abc import Sequence

from pydantic import BaseModel

from config.settings import Settings
from core.exceptions import ToolError
from core.tools.base import Tool
from core.tools.check import ToolState, check_tool
from core.tools.client import build_client
from core.tools.crtsh import CrtshTool
from core.utils.logger import get_logger


logger = get_logger(__name__)

# Each name is also its section in tools.toml: [tools.<name>].
TOOLS: dict[str, type[Tool]] = {
    "crtsh": CrtshTool,
}


async def run_tool(
    name: str,
    query: str,
    settings: Settings,
) -> Sequence[BaseModel]:
    """Run one tool. Raises ToolError if it cannot be used or fails."""
    if name not in TOOLS:
        raise ToolError(f"unknown tool: {name}")

    status = check_tool(name, settings.tools.by_name()[name])
    if status.state is not ToolState.READY:
        hint = f" ({status.hint})" if status.hint else ""
        raise ToolError(f"tool {name} cannot be used: {status.state}{hint}")

    logger.info("running %s on %s", name, query)
    async with build_client(settings.network) as client:
        return await TOOLS[name](client, settings.tools).search(query)
