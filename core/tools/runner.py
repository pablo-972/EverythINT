import json
from dataclasses import dataclass

from config.sections.tools import ToolsSettings
from core.db.cache import ToolCache
from core.models.results import Params, ToolResult
from core.tools.gateways.browser import Browser
from core.tools.gateways.network import Network
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


@dataclass(frozen=True)
class ToolRunner:
    """Runs the tools of the agents, with what they need: the network, the
    browser, their settings, and the cache, which answers first when it can."""

    network: Network
    browser: Browser
    cache: ToolCache
    settings: ToolsSettings

    async def run(self, tool: Tool, params: Params) -> ToolResult:
        result = await self.cache.find(tool.name, params)
        if result is not None:
            return result

        logger.info("running %s %s", tool.name, json.dumps(params))
        result = await tool.execute(
            params,
            self.network,
            self.browser,
            self.settings,
        )
        await self.cache.save(result)
        return result
