from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel

from config.sections.ai import ModelSettings, ProviderSettings
from core.ai.loop.choose import choose_tool
from core.ai.loop.context import Context
from core.ai.loop.execute import execute_tool, is_repeated
from core.ai.loop.observe import Observation, observe
from core.ai.loop.params import fill_params
from core.exceptions import AgentError
from core.tools.tool import Tool, ToolResult
from core.utils.logger import get_logger


logger = get_logger(__name__)

MAX_STEPS = 5


@dataclass(frozen=True)
class Agent:
    name: str
    tools: tuple[Tool, ...]
    clean_target: Callable[[str], str]
    """Raises ValueError if it cannot investigate that."""


class AgentResult(BaseModel):
    steps: list[ToolResult]
    observation: Observation


async def run(
    agent: Agent,
    target: str,
    request: str,
    *,
    model: ModelSettings,
    provider: ProviderSettings,
) -> AgentResult:
    """In each step the model chooses a tool, fills its parameters and looks
    at the results, until the request is answered."""
    try:
        target = agent.clean_target(target)
    except ValueError as exc:
        raise AgentError(str(exc)) from exc

    context = Context(target, request, model, provider)
    observation = Observation(answer="", is_answered=False)

    while len(context.steps) < MAX_STEPS and not observation.is_answered:
        tool, reason = await choose_tool(context, agent.tools)
        logger.info("%s chooses %s: %s", agent.name, tool.name, reason)

        params = await fill_params(context, tool, reason)
        if is_repeated(context, tool, params):
            logger.warning("%s was already run with that, stopping", tool.name)
            break

        await execute_tool(context, tool, params)

        observation = await observe(context)
        logger.info("%s sees: %s", agent.name, observation.answer)

    return AgentResult(steps=context.steps, observation=observation)
