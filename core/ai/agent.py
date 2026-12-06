from collections.abc import Callable
from dataclasses import dataclass

import httpx
from pydantic import BaseModel

from config.sections.ai import AgentSettings, ProviderSettings
from config.sections.tools import ToolsSettings
from core.ai.loop.choose import choose_tool
from core.ai.loop.context import Context
from core.ai.loop.execute import execute_tool
from core.ai.loop.observe import Observation, observe
from core.ai.loop.params import fill_params
from core.exceptions import AgentError, ModelError
from core.tools.base.result import ToolResult
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


@dataclass(frozen=True)
class Agent:
    name: str
    tools: tuple[Tool, ...]
    clean_target: Callable[[str], str]
    """Raises ValueError if it cannot investigate that."""


class AgentResult(BaseModel):
    steps: list[ToolResult]
    observation: Observation
    error: str | None = None
    """Why it stopped early. What it found until then is kept."""

    tokens: int


async def run(
    agent: Agent,
    target: str,
    request: str,
    *,
    settings: AgentSettings,
    provider: ProviderSettings,
    client: httpx.AsyncClient,
    tools: ToolsSettings,
) -> AgentResult:
    """In each step the model chooses a tool, fills its parameters and looks
    at the results, until the request is answered."""
    try:
        target = agent.clean_target(target)
    except ValueError as exc:
        raise AgentError(str(exc)) from exc

    context = Context(target, request, settings, provider, client, tools)
    observation = Observation(answer="", is_answered=False)
    error = None

    try:
        while (
            len(context.steps) < settings.max_steps
            and not observation.is_answered
        ):
            tool, reason = await choose_tool(context, agent.tools)
            logger.info("%s chooses %s: %s", agent.name, tool.name, reason)

            params = await fill_params(context, tool, reason)
            if context.has_run(tool, params):
                logger.warning("%s was already run with that", tool.name)
                break

            result = await execute_tool(context, tool, params)
            context.steps.append(result)

            observation = await observe(context)
            logger.info("%s sees: %s", agent.name, observation.answer)
    except ModelError as exc:
        logger.warning("%s stopped: %s", agent.name, exc)
        error = str(exc)

    return AgentResult(
        steps=context.steps,
        observation=observation,
        error=error,
        tokens=context.tokens,
    )
