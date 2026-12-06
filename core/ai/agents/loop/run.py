import httpx

from config.sections.ai import AgentSettings, ProviderSettings
from config.sections.tools import ToolsSettings
from core.ai.agents.loop.choose import choose_tool
from core.ai.agents.loop.context import Context
from core.ai.agents.loop.execute import execute_tool
from core.ai.agents.loop.models import Agent, AgentResult, Step
from core.ai.agents.loop.observe import observe
from core.ai.agents.loop.params import fill_params
from core.ai.chat.conversation import Conversation
from core.exceptions import AgentError, ModelError
from core.utils.logger import get_logger


logger = get_logger(__name__)

INTRO = """\
You investigate {target} with public information, using tools. You choose
what the program does and it does it. You only answer JSON.

Request of the user: {request}
"""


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
    at the results for leads to follow, until none is left."""
    try:
        target = agent.clean_target(target)
    except ValueError as exc:
        raise AgentError(str(exc)) from exc

    intro = INTRO.format(target=target, request=request)
    conversation = Conversation(intro, settings, provider)
    tool_names = tuple(tool.name for tool in agent.tools)
    context = Context(
        target=target,
        settings=settings,
        conversation=conversation,
        client=client,
        tools=tools,
        tool_names=tool_names,
    )
    steps: list[Step] = []
    answer = ""
    error = None
    repeated = None

    try:
        # A turn that repeats a step counts too, so that it cannot go on.
        for _ in range(settings.max_steps):
            tool, reason = await choose_tool(context, agent.tools, repeated)
            logger.info("%s chooses %s: %s", agent.name, tool.name, reason)

            params = await fill_params(context, tool, reason)
            if context.has_run(tool, params):
                logger.warning("%s was already run with that", tool.name)
                repeated = tool.name
                continue
            repeated = None

            result = await execute_tool(context, tool, params)
            context.steps.append(result)
            # Kept before observing, in case the model fails then.
            steps.append(Step(reason=reason, result=result))

            observation = await observe(context)
            steps[-1] = steps[-1].model_copy(
                update={"seen": observation.answer, "leads": observation.leads},
            )
            answer = observation.answer
            context.add_leads(observation.leads)
            logger.info("%s sees: %s", agent.name, answer)

            pending = context.pending_leads()
            if not pending:
                break
            logger.info("%s follows: %s", agent.name, ", ".join(pending))
    except ModelError as exc:
        logger.warning("%s stopped: %s", agent.name, exc)
        error = str(exc)

    return AgentResult(
        steps=steps,
        answer=answer,
        leads=context.pending_leads(),
        error=error,
        tokens=conversation.tokens,
    )
