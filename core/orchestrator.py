from typing import TYPE_CHECKING

from config.exceptions import ConfigError
from config.paths import DB_PATH
from config.settings import Settings
from core.tools.network import Network


if TYPE_CHECKING:
    from core.ai.agents.models import AgentResult
    from core.ai.planning.models import SearchResult, Task


async def run_search(request: str, settings: Settings) -> "SearchResult":
    """Let the planner search with the agents, one after another."""
    # LiteLLM and SQLAlchemy take time to load: only a search waits for them.
    from core.ai.agents.registry import AGENTS
    from core.ai.agents.runner import AgentRunner
    from core.ai.planner import Planner
    from core.db.cache import ToolCache
    from core.db.database import open_db
    from core.db.memory import Memory
    from core.tools.runner import ToolRunner

    agents_by_name = {agent.name: agent for agent in AGENTS}
    for name in agents_by_name:
        if name not in settings.agents:
            raise ConfigError(f"ai.toml has no [agents.{name}]")

    planner = Planner(
        settings.planner,
        settings.provider_of(settings.planner),
        list(AGENTS),
    )

    async with (
        open_db(DB_PATH) as sessions,
        Network(settings.network) as network,
    ):
        cache = ToolCache(sessions, settings.cache)
        tools = ToolRunner(network, cache, settings.tools)
        memory = Memory(sessions, settings.cache)
        runner = AgentRunner(settings, tools, memory)

        async def run_task(task: "Task") -> "AgentResult":
            return await runner.run(
                agents_by_name[task.agent],
                task.target,
                request,
                missing=task.missing,
            )

        return await planner.search(request, run_task)
