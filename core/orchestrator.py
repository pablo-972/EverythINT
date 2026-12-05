from typing import TYPE_CHECKING

from config.load import load_settings
from config.sections.ai import ProviderSettings
from config.sections.path import LOG_PATH
from core.exceptions import AgentError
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

    agents = {item.name: item for item in (domains.AGENT,)}
    if name not in agents:
        raise AgentError(f"unknown agent: {name} (known: {', '.join(agents)})")

    model = settings.agents.get_model(name)
    provider = settings.providers.get(model.provider, ProviderSettings())
    return await agent.run(
        agents[name],
        target,
        request,
        model=model,
        provider=provider,
    )
