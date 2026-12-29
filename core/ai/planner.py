from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from config.sections.ai import PlannerSettings, ProviderSettings
from core.ai.agents.agent import Agent
from core.ai.chat import Chat
from core.ai.planning.evaluate import evaluate
from core.ai.planning.plan import Plan, plan_tasks, replan_tasks
from core.exceptions import ModelError
from core.models.search import (
    AgentResult,
    Evaluation,
    SearchResult,
    Task,
    TaskResult,
)
from core.utils.logger import get_logger


logger = get_logger(__name__)

# How the caller runs the agent of a task: the planner does not know their
# settings nor the HTTP client.
TaskRunner = Callable[[Task], Awaitable[AgentResult]]

# What is missing when an agent answered with what its model knows.
CHECK = "the result of a tool that confirms it: nothing was looked up yet"

# What is missing when the model could not judge the answers.
NOT_JUDGED = "a judgement of the answers: the model of the planner failed"

INTRO = """\
You plan an investigation with public information. You do not search: you give
tasks to agents, and each one searches with its own tools. You only answer
JSON.
"""


@dataclass
class Planner:
    """Plans a search, runs its tasks, evaluates what the agents found and
    plans again what is missing, in one chat, so that it remembers
    what it planned and found."""

    settings: PlannerSettings
    provider: ProviderSettings
    agents: list[Agent]
    chat: Chat = field(init=False)

    def __post_init__(self) -> None:
        self.chat = Chat(INTRO, self.settings, self.provider)

    async def search(self, request: str, run_task: TaskRunner) -> SearchResult:
        """Rounds of tasks until the request is achieved or max_rounds. If the
        model fails after the first plan, the search ends with what the agents
        found until then."""
        logger.info("search: %s", request)
        max_tasks = self.settings.max_tasks
        plan = await plan_tasks(
            self.chat,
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

            try:
                evaluation = await evaluate(self.chat, request, results)
            except ModelError as exc:
                logger.warning("the evaluation failed: %s", exc)
                failed = Evaluation(missing=NOT_JUDGED, is_achieved=False)
                evaluations.append(failed)
                break

            is_last = round_number == self.settings.max_rounds
            to_check = _list_unchecked(results)
            if to_check and not is_last:
                # Achieved or not, it is not good enough while there is a
                # round to check it.
                changes = {"is_achieved": False, "missing": CHECK}
                evaluation = evaluation.model_copy(update=changes)

            evaluations.append(evaluation)
            if evaluation.is_achieved or is_last:
                break

            round_number += 1
            if to_check:
                # The same tasks go again, without asking the model.
                logger.info("not checked: the same agents look again")
                plan = Plan(reason=CHECK, tasks=to_check)
                continue

            done = [task_result.task for task_result in tasks]
            try:
                plan = await replan_tasks(
                    self.chat,
                    self.agents,
                    max_tasks,
                    evaluation.missing,
                    done,
                )
            except ModelError as exc:
                logger.warning("no new plan: %s", exc)
                break

        tokens = self.chat.tokens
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
        logger.info("%s on %s", task.agent, task.target)
        if task.missing:
            logger.info("%s looks for: %s", task.agent, task.missing)
        result = await run_task(task)
        return TaskResult(task=task, round=round_number, result=result)


def _list_unchecked(results: list[TaskResult]) -> list[Task]:
    """The tasks answered with what a model knows, to be done again."""
    tasks = []
    for task_result in results:
        if not task_result.result.is_checked:
            task = task_result.task
            tasks.append(task.model_copy(update={"missing": CHECK}))

    return tasks
