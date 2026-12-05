from typing import TYPE_CHECKING

from config.load import load_settings
from config.sections.ai import ProviderSettings
from config.sections.path import LOG_PATH
from core.exceptions import AgentError, ConfigError
from core.tools.base.network import build_client
from core.utils.logger import setup_logging


if TYPE_CHECKING:
    from core.ai.agent import AgentResult


async def run_agent(
    name: str,
    target: str,
    request: str,
    log_level: str | None = None,
) -> "AgentResult":
    """Load the settings, set up the logs and run the agent with its model."""
    # LiteLLM takes seconds to load: only an agent waits for it.
    from core.ai import agent
    from core.ai.agents import domains

    settings = load_settings()
    setup_logging(level=log_level or settings.log.level, log_dir=LOG_PATH)

    available_agents = [domains.AGENT]
    agents_by_name = {known.name: known for known in available_agents}
    if name not in agents_by_name:
        names = ", ".join(agents_by_name)
        raise AgentError(f"unknown agent: {name} (known: {names})")

    agent_settings = settings.agents.get(name)
    if agent_settings is None:
        raise ConfigError(f"ai.toml has no [agents.{name}]")

    provider = settings.providers.get(
        agent_settings.provider,
        ProviderSettings(),
    )
    async with build_client(settings.network) as client:
        return await agent.run(
            agents_by_name[name],
            target,
            request,
            model=agent_settings,
            provider=provider,
            max_steps=agent_settings.max_steps,
            client=client,
            tools=settings.tools,
        )
