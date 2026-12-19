from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import BaseModel

from config.sections.ai import AgentSettings, ProviderSettings
from core.ai.agents.turns.context import (
    Context,
    clean_line,
    describe_result,
)
from core.ai.agents.turns.observe import observe
from core.ai.agents.turns.tool import choose_tool, fill_params
from core.ai.chat import Chat
from core.db.memory import Memory, Recollection
from core.exceptions import AgentError, ModelError
from core.tools.runner import ToolRunner
from core.tools.tool import Tool, ToolResult
from core.utils.logger import get_logger


logger = get_logger(__name__)

INTRO = """\
You investigate {target} with public information, using tools. You choose
what the program does and it does it. You only answer JSON.

Request of the user: {request}
"""

MISSING = """
Earlier rounds answered part of it. Still missing: {missing}
"""

# A model that repeats a step after being told so is stuck: it stops.
MAX_REPEATS = 2

MEMORY = """
What earlier searches found on {target}, the newest first. The results are
facts; what a model saw in them may be wrong:
<memory>
{memory}
</memory>
"""


@dataclass(frozen=True)
class Agent:
    name: str
    description: str
    """What it finds and what its target is, for the planner."""

    tools: tuple[Tool, ...]
    clean_target: Callable[[str], str]
    """Raises ValueError if it cannot investigate that."""


class Step(BaseModel):
    """One turn of the loop: why the model chose the tool, what the tool
    returned, and what the model saw in it."""
    reason: str
    result: ToolResult
    seen: str = ""
    leads: list[str] = []


class AgentResult(BaseModel):
    steps: list[Step]
    recalled: list[Recollection] = []
    """What it started from: results of earlier searches on its target."""

    answer: str
    """What the model saw in the last step."""

    leads: list[str]
    """The ones it did not look into before it stopped."""

    error: str | None = None
    """Why it stopped early. What it found until then is kept."""

    tokens: int


async def run(
    agent: Agent,
    target: str,
    request: str,
    *,
    missing: str = "",
    settings: AgentSettings,
    provider: ProviderSettings,
    runner: ToolRunner,
    memory: Memory,
) -> AgentResult:
    """In each step the model chooses a tool, fills its parameters and looks
    at the results for leads to follow, until none is left. The request is
    the user's; missing, what earlier rounds did not find."""
    try:
        target = agent.clean_target(target)
    except ValueError as exc:
        raise AgentError(str(exc)) from exc

    recollections = await memory.recall(target)
    intro = INTRO.format(target=target, request=request)
    if missing:
        intro += MISSING.format(missing=clean_line(missing))
    if recollections:
        logger.info(
            "%s remembers %d results on %s",
            agent.name,
            len(recollections),
            target,
        )
        intro += _describe_memory(target, recollections, settings)

    chat = Chat(intro, settings, provider)
    # What was done before counts as done: it is not repeated, and the target
    # is not pending if a tool already looked at it.
    remembered = [recollection.result for recollection in recollections]
    context = Context(
        target=target,
        settings=settings,
        chat=chat,
        tools=agent.tools,
        steps=remembered,
    )
    steps: list[Step] = []
    seen: list[str] = []
    error = None
    repeated = None
    repeats = 0

    try:
        # A turn that repeats a step counts too, so that it cannot go on.
        for _ in range(settings.max_steps):
            tool, reason = await choose_tool(context, repeated)
            if tool is None:
                logger.info("%s is done: %s", agent.name, reason)
                break
            logger.info("%s chooses %s: %s", agent.name, tool.name, reason)

            params = await fill_params(context, tool, reason)
            if context.has_run(tool, params):
                logger.warning("%s was already run with that", tool.name)
                repeats += 1
                if repeats == MAX_REPEATS:
                    logger.warning("%s keeps repeating: it stops", agent.name)
                    break
                repeated = tool.name
                continue
            repeated = None
            repeats = 0

            result = await runner.run(tool, params)
            context.steps.append(result)
            step = Step(reason=reason, result=result)
            # Kept before observing, in case the model fails then.
            steps.append(step)

            observation = await observe(context, [result])
            await memory.remember(
                result,
                request=request,
                model=settings.name,
                seen=observation.answer,
                leads=observation.leads,
            )
            step.seen = observation.answer
            step.leads = observation.leads
            seen.append(observation.answer)
            context.add_leads(observation.leads)
            logger.info("%s sees: %s", agent.name, observation.answer)

            pending = context.pending_leads()
            if not pending:
                break
            logger.info("%s follows: %s", agent.name, ", ".join(pending))

        # Done with what it remembered: its answer comes from there.
        if not steps and remembered:
            observation = await observe(context, remembered)
            seen.append(observation.answer)
            context.add_leads(observation.leads)
            logger.info("%s remembers: %s", agent.name, observation.answer)
    except ModelError as exc:
        logger.warning("%s stopped: %s", agent.name, exc)
        error = str(exc)

    return AgentResult(
        steps=steps,
        recalled=recollections,
        # What it saw in each step, in order: the last one alone would lose
        # what the first tools found.
        answer=" ".join(seen),
        leads=context.pending_leads(),
        error=error,
        tokens=chat.tokens,
    )


def _describe_memory(
    target: str,
    recollections: list[Recollection],
    settings: AgentSettings,
) -> str:
    lines = []
    for recollection in recollections:
        result = recollection.result
        age = _describe_age(recollection.ran_at)
        described = describe_result(result, settings)
        # The first line names the run: when it ran goes after it.
        described[0] += f", {age}"
        lines += described
        if recollection.seen:
            request = clean_line(recollection.request)
            seen = clean_line(recollection.seen)
            lines.append(f'  seen for "{request}": {seen}')

    return MEMORY.format(target=target, memory="\n".join(lines))


def _describe_age(moment: datetime) -> str:
    hours = int((datetime.now(UTC) - moment).total_seconds() // 3600)
    if hours < 1:
        return "less than an hour ago"
    if hours == 1:
        return "1 hour ago"

    return f"{hours} hours ago"
