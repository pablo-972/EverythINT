from typing import TYPE_CHECKING

from config.settings import Settings
from core.tools.base.network import build_client


if TYPE_CHECKING:
    from core.ai.agents.loop.models import AgentResult
    from core.ai.planning.models import SearchResult, Task


async def run_search(request: str, settings: Settings) -> "SearchResult":
    """Let the planner search with the agents, one after another."""
    # LiteLLM takes seconds to load: only a search waits for it.
    from core.ai.agents.loop.run import run
    from core.ai.agents.registry import AGENTS
    from core.ai.planner import Planner

    agents_by_name = {agent.name: agent for agent in AGENTS}
    planner = Planner(
        settings.planner,
        settings.provider_of(settings.planner),
        list(AGENTS),
    )

    async with build_client(settings.network) as client:

        async def run_task(task: "Task") -> "AgentResult":
            agent_settings = settings.agents[task.agent]
            return await run(
                agents_by_name[task.agent],
                task.target,
                task.objective,
                settings=agent_settings,
                provider=settings.provider_of(agent_settings),
                client=client,
                tools=settings.tools,
            )

        return await planner.search(request, run_task)
