from collections.abc import Iterable
from dataclasses import replace

from config.exceptions import ConfigError
from config.paths import DB_PATH
from config.settings import Settings
from core.ai.agents.agent import Agent
from core.models.search import AgentResult, SearchResult, Task
from core.tools.gateways.browser import Browser, find_browser_problem
from core.tools.gateways.network import Network
from core.tools.gateways.program import find_program
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


async def run_search(request: str, settings: Settings) -> SearchResult:
    """Let the planner search with the agents, one after another."""
    # LiteLLM and SQLAlchemy take time to load: only a search waits for them.
    from core.ai.agents.registry import AGENTS
    from core.ai.agents.runner import AgentRunner
    from core.ai.planner import Planner
    from core.db.cache import ToolCache
    from core.db.database import open_db
    from core.db.memory import Memory
    from core.tools.runner import ToolRunner

    for agent in AGENTS:
        if agent.name not in settings.agents:
            raise ConfigError(f"ai.toml has no [agents.{agent.name}]")

    agents = _drop_unusable(AGENTS)
    agents_by_name = {agent.name: agent for agent in agents}

    planner = Planner(
        settings.planner,
        settings.provider_of(settings.planner),
        agents,
    )

    async with (
        open_db(DB_PATH) as sessions,
        Network(settings.network) as network,
        Browser() as browser,
    ):
        cache = ToolCache(sessions, settings.cache)
        tools = ToolRunner(network, browser, cache, settings.tools)
        memory = Memory(sessions, settings.cache)
        runner = AgentRunner(settings, tools, memory)

        async def run_task(task: Task) -> AgentResult:
            return await runner.run(agents_by_name[task.agent], task, request)

        return await planner.search(request, run_task)


def _drop_unusable(agents: Iterable[Agent]) -> list[Agent]:
    """The agents without the tools that cannot run here, so that no model
    spends steps on them, and without the agents left with none."""
    usable = [_drop_unusable_tools(agent) for agent in agents]
    return [agent for agent in usable if agent.tools]


def _drop_unusable_tools(agent: Agent) -> Agent:
    tools = []
    for tool in agent.tools:
        problem = _find_problem(tool)
        if problem is None:
            tools.append(tool)
            continue
        logger.warning(
            "%s goes without %s: %s",
            agent.name,
            tool.name,
            problem,
        )

    return replace(agent, tools=tuple(tools))


def _find_problem(tool: Tool) -> str | None:
    """Why it cannot run here, or None if it can."""
    if tool.program is not None and find_program(tool.program) is None:
        return f"{tool.program} is not installed"
    if tool.needs_browser:
        return find_browser_problem()

    return None
