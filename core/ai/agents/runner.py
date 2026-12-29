from dataclasses import dataclass
from datetime import UTC, datetime

from config.sections.ai import AgentSettings
from config.settings import Settings
from core.ai.agents.agent import Agent
from core.ai.agents.turns.context import Context, describe_result
from core.ai.agents.turns.loop import AgentLoop
from core.ai.chat import Chat
from core.db.memory import Memory
from core.exceptions import ModelError
from core.models.findings import Finding
from core.models.results import Item
from core.models.search import AgentResult, Task
from core.tools.runner import ToolRunner
from core.utils.lists import unique
from core.utils.logger import get_logger
from core.utils.text import clean_line, describe_age


logger = get_logger(__name__)

# Results in an answer that the model did not write. The report has them all.
MAX_LISTED = 10

INTRO = """\
You investigate {target} with public information, using tools. You choose
what the program does and it does it. You only answer JSON.

The user asked: {request}
"""

OTHERS = """
You only investigate {target}. Other agents investigate {others}: ignore what
the user asks about it.
"""

MISSING = """
Earlier rounds answered part of it. Still missing: {missing}
"""

MEMORY = """
What earlier searches found on {target}, the newest first. The results are
facts; what a model saw in them may be wrong:
<memory>
{memory}
</memory>
"""


@dataclass(frozen=True)
class AgentRunner:
    """Runs the agents, with what they need: their settings, the tools and
    the memory of earlier searches."""

    settings: Settings
    tools: ToolRunner
    memory: Memory

    async def run(
        self,
        agent: Agent,
        task: Task,
        request: str,
    ) -> AgentResult:
        """In each step the model chooses a tool, fills its parameters and
        looks at the results for leads to follow, until none is left. It sees
        the request of the user, and which part of it is its task."""
        target = task.target
        remembered = await self.memory.recall(target)
        if remembered:
            logger.info(
                "%s remembers %d results on %s",
                agent.name,
                len(remembered),
                target,
            )

        settings = self.settings.agents[agent.name]
        intro = _build_intro(target, task, request, remembered, settings)
        chat = Chat(intro, settings, self.settings.provider_of(settings))
        # What was done before counts as done: it is not repeated, and the
        # target is not pending if a tool already looked at it.
        context = Context(
            target=target,
            settings=settings,
            chat=chat,
            tools=agent.tools,
            findings=list(remembered),
        )
        loop = AgentLoop(
            agent.name,
            request,
            context,
            self.tools,
            self.memory,
        )
        error = None

        try:
            await loop.follow_leads()
            # Done with what it remembered: its answer comes from there.
            if remembered and context.findings == remembered:
                await loop.look_back()
        except ModelError as exc:
            logger.warning("%s stopped: %s", agent.name, exc)
            error = str(exc)
            loop.seen.append(_list_unseen(context.findings, loop.seen))

        # What it saw in each step, in order: the last one alone would lose
        # what the first tools found.
        answer = " ".join(loop.seen).strip()
        return AgentResult(
            findings=context.findings,
            answer=answer,
            is_checked=bool(context.findings) or not answer,
            leads=context.pending_leads(),
            error=error,
            tokens=chat.tokens,
        )


def _build_intro(
    target: str,
    task: Task,
    request: str,
    findings: list[Finding],
    settings: AgentSettings,
) -> str:
    """What the agent knows before its first turn."""
    intro = INTRO.format(target=target, request=request)
    if task.others:
        intro += OTHERS.format(target=target, others=", ".join(task.others))
    if task.missing:
        intro += MISSING.format(missing=clean_line(task.missing))
    if findings:
        intro += _describe_memory(target, findings, settings)

    return intro


def _describe_memory(
    target: str,
    findings: list[Finding],
    settings: AgentSettings,
) -> str:
    now = datetime.now(UTC)
    lines = []
    for finding in findings:
        described = describe_result(finding.result, settings)
        if finding.remembered_at is not None:
            # The first line names the run: when it ran goes after it.
            described[0] += f", {describe_age(finding.remembered_at, now)}"
        lines += described
        if finding.seen:
            request = clean_line(finding.request)
            seen = clean_line(finding.seen)
            lines.append(f'  seen for "{request}": {seen}')

    return MEMORY.format(target=target, memory="\n".join(lines))


def _list_unseen(findings: list[Finding], seen: list[str]) -> str:
    """The results that the model could not look at, as they are: all of them
    if it saw none."""
    items: list[Item] = []
    for finding in findings:
        if not seen or not finding.seen:
            items += finding.result.results

    items = unique(items)
    listed = [f"{item.name} {item.type} {item.value}" for item in items]
    if len(listed) > MAX_LISTED:
        hidden = len(listed) - MAX_LISTED
        listed = [*listed[:MAX_LISTED], f"and {hidden} more"]

    return ", ".join(listed)
