from dataclasses import dataclass, field

from core.ai.agents.turns.choose import choose_tool, fill_params
from core.ai.agents.turns.context import Context
from core.ai.agents.turns.observe import Observation, observe
from core.db.memory import Memory
from core.models.findings import Finding
from core.models.results import Params, ToolResult
from core.tools.runner import ToolRunner
from core.tools.tool import Tool
from core.utils.logger import get_logger


logger = get_logger(__name__)

# A model that repeats a step after being told so is stuck: it stops.
MAX_REPEATS = 2


@dataclass
class AgentLoop:
    """The turns of one run. If the model fails in one, the findings until
    then are still in the context."""

    agent_name: str
    question: str
    context: Context
    tools: ToolRunner
    memory: Memory
    seen: list[str] = field(default_factory=list)
    """What the model said each time it looked at some results."""

    async def follow_leads(self) -> None:
        """Take steps until the model is done, no lead is left, it keeps
        repeating or it reaches max_steps."""
        repeated = None
        repeats = 0

        # A turn that repeats a step counts too, so that it cannot go on.
        for _ in range(self.context.settings.max_steps):
            tool, reason = await choose_tool(self.context, repeated)
            if tool is None:
                logger.info("%s is done: %s", self.agent_name, reason)
                if not self.context.findings:
                    # Nothing was looked up: this is all its answer.
                    self.seen.append(reason)
                return
            logger.info("%s chooses %s: %s", self.agent_name, tool.name, reason)

            params = await fill_params(self.context, tool, reason)
            if self.context.has_run(tool, params):
                logger.warning("%s was already run with that", tool.name)
                repeats += 1
                if repeats == MAX_REPEATS:
                    logger.warning(
                        "%s keeps repeating: it stops",
                        self.agent_name,
                    )
                    return
                repeated = tool.name
                continue
            repeated = None
            repeats = 0

            await self._take_step(tool, params, reason)
            pending = self.context.pending_leads()
            if not pending:
                return
            logger.info("%s follows: %s", self.agent_name, ", ".join(pending))

    async def look_back(self) -> None:
        """Look again at the findings, all of them remembered, without any
        step."""
        results = [finding.result for finding in self.context.findings]
        observation = await self._observe(results)
        logger.info("%s remembers: %s", self.agent_name, observation.answer)

    async def _take_step(self, tool: Tool, params: Params, reason: str) -> None:
        """Run the tool, look at what it found and remember it."""
        result = await self.tools.run(tool, params)
        finding = Finding(result=result, reason=reason, request=self.question)
        # Kept before observing, in case the model fails then.
        self.context.findings.append(finding)

        observation = await self._observe([result])
        finding.seen = observation.answer
        finding.leads = observation.leads
        await self.memory.remember(finding, model=self.context.settings.name)
        logger.info("%s sees: %s", self.agent_name, finding.seen)

    async def _observe(self, results: list[ToolResult]) -> Observation:
        observation = await observe(self.context, results)
        self.seen.append(observation.answer)
        self.context.add_leads(observation.leads)
        return observation
