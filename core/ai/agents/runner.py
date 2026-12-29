from dataclasses import dataclass
from datetime import UTC, datetime

from config.sections.ai import AgentSettings
from config.settings import Settings
from core.ai.agents.agent import Agent
from core.ai.agents.turns.context import Context, describe_result
from core.ai.agents.turns.loop import AgentLoop
from core.ai.chat import Chat
from core.db.memory import Memory
from core.exceptions import AgentError, ModelError
from core.models.findings import Finding
from core.models.search import AgentResult
from core.tools.runner import ToolRunner
from core.utils.logger import get_logger
from core.utils.text import clean_line, describe_age


logger = get_logger(__name__)

INTRO = """\
You investigate {target} with public information, using tools. You choose
what the program does and it does it. You only answer JSON.

What to find: {question}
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
        target: str,
        question: str,
        *,
        missing: str = "",
    ) -> AgentResult:
        """In each step the model chooses a tool, fills its parameters and
        looks at the results for leads to follow, until none is left. The
        question is what the planner asked it; missing, what earlier rounds
        did not find."""
        try:
            target = agent.clean_target(target)
        except ValueError as exc:
            raise AgentError(str(exc)) from exc

        remembered = await self.memory.recall(target)
        if remembered:
            logger.info(
                "%s remembers %d results on %s",
                agent.name,
                len(remembered),
                target,
            )

        settings = self.settings.agents[agent.name]
        intro = _build_intro(target, question, missing, remembered, settings)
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
            question,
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

        # What it saw in each step, in order: the last one alone would lose
        # what the first tools found.
        answer = " ".join(loop.seen)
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
    question: str,
    missing: str,
    findings: list[Finding],
    settings: AgentSettings,
) -> str:
    """What the agent knows before its first turn."""
    intro = INTRO.format(target=target, question=question)
    if missing:
        intro += MISSING.format(missing=clean_line(missing))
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
