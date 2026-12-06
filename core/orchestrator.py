from typing import TYPE_CHECKING

from config.load import load_settings
from config.sections.ai import ModelSettings, ProviderSettings
from config.sections.path import LOG_PATH
from config.settings import Settings
from core.exceptions import ConfigError
from core.tools.base.network import build_client
from core.utils.logger import setup_logging


if TYPE_CHECKING:
    from core.ai.agents.loop.models import Agent, AgentResult
    from core.ai.planning.models import SearchResult, Task


async def run_search(
    request: str,
    log_level: str | None = None,
) -> "SearchResult":
    """Load the settings, set up the logs and let the planner search with the
    agents, one after another."""
    # LiteLLM takes seconds to load: only a search waits for it.
    from core.ai.agents import domains
    from core.ai.agents.loop.run import run
    from core.ai.planner import Planner

    settings = _load_settings(log_level)
    available_agents = [domains.AGENT]
    agents_by_name = {known.name: known for known in available_agents}
    _check_agent_settings(settings, agents_by_name)

    search_planner = Planner(
        settings.planner,
        _get_provider(settings, settings.planner),
        available_agents,
    )

    async with build_client(settings.network) as client:

        async def run_task(task: "Task") -> "AgentResult":
            agent_settings = settings.agents[task.agent]
            return await run(
                agents_by_name[task.agent],
                task.target,
                task.objective,
                settings=agent_settings,
                provider=_get_provider(settings, agent_settings),
                client=client,
                tools=settings.tools,
            )

        return await search_planner.search(request, run_task)


def _load_settings(log_level: str | None) -> Settings:
    settings = load_settings()
    if log_level is None:
        log_level = settings.log.level

    setup_logging(level=log_level, log_dir=LOG_PATH)
    return settings


def _check_agent_settings(
    settings: Settings,
    agents_by_name: dict[str, "Agent"],
) -> None:
    """Before planning, so that a missing section does not stop it halfway."""
    missing = []
    for name in agents_by_name:
        if name not in settings.agents:
            missing.append(name)

    if missing:
        sections = ", ".join(f"[agents.{name}]" for name in missing)
        raise ConfigError(f"ai.toml has no {sections}")


def _get_provider(settings: Settings, model: ModelSettings) -> ProviderSettings:
    """Its section in ai.toml, or LiteLLM's defaults without one."""
    return settings.providers.get(model.provider, ProviderSettings())
