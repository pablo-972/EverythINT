from dataclasses import dataclass, field

from config.sections.ai import PlannerSettings, ProviderSettings
from core.ai.agents.loop.models import Agent
from core.ai.chat.conversation import Conversation
from core.ai.planning.evaluate import evaluate
from core.ai.planning.models import (
    Evaluation,
    SearchResult,
    Task,
    TaskResult,
    TaskRunner,
)
from core.ai.planning.plan import plan_tasks, replan_tasks
from core.utils.logger import get_logger


logger = get_logger(__name__)


INTRO = """\
You plan an investigation with public information. You do not search: you give
tasks to agents, and each one searches with its own tools. You only answer
JSON.
"""


@dataclass
class Planner:
    """Plans a search, runs its tasks, evaluates what the agents found and
    plans again what is missing, in one conversation, so that it remembers
    what it planned and found."""
    settings: PlannerSettings
    provider: ProviderSettings
    agents: list[Agent]
    conversation: Conversation = field(init=False)

    def __post_init__(self) -> None:
        self.conversation = Conversation(INTRO, self.settings, self.provider)

    async def search(self, request: str, run_task: TaskRunner) -> SearchResult:
        """Rounds of tasks until the request is achieved or max_rounds."""
        max_tasks = self.settings.max_tasks
        plan = await plan_tasks(
            self.conversation,
            self.agents,
            max_tasks,
            request,
        )
        tasks: list[TaskResult] = []
        evaluations: list[Evaluation] = []
        round_number = 1
        while True:
            results = []
            for task in plan.tasks:
                results.append(await self._run(task, round_number, run_task))
            tasks += results

            evaluation = await evaluate(self.conversation, results)
            evaluations.append(evaluation)
            is_last = round_number == self.settings.max_rounds
            if evaluation.is_achieved or is_last:
                break

            round_number += 1
            plan = await replan_tasks(
                self.conversation,
                self.agents,
                max_tasks,
                evaluation.missing,
            )

        tokens = self.conversation.tokens
        for task_result in tasks:
            tokens += task_result.result.tokens

        return SearchResult(
            request=request,
            tasks=tasks,
            evaluations=evaluations,
            tokens=tokens,
        )

    async def _run(
        self,
        task: Task,
        round_number: int,
        run_task: TaskRunner,
    ) -> TaskResult:
        logger.info("%s on %s: %s", task.agent, task.target, task.objective)
        result = await run_task(task)
        return TaskResult(task=task, round=round_number, result=result)
