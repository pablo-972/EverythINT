from datetime import UTC, datetime
from typing import TYPE_CHECKING, Self

from pydantic import BaseModel

from core.tools.base.result import Item, Params


if TYPE_CHECKING:
    from core.ai.agents.loop.models import Step
    from core.ai.planning.models import SearchResult, TaskResult


# Values by name and type, each once.
Found = dict[str, dict[str, list[str]]]


class Answer(BaseModel):
    text: str
    achieved: bool
    missing: str


class PlannedTask(BaseModel):
    agent: str
    target: str
    task: str


class Evaluation(BaseModel):
    achieved: bool
    missing: str


class Round(BaseModel):
    round: int
    tasks: list[PlannedTask]
    evaluation: Evaluation


class StepReport(BaseModel):
    tool: str
    reason: str
    params: Params
    results: int
    error: str | None
    seen: str
    leads: list[str]

    def describe_params(self) -> str:
        """name: value, lists joined by commas and params by dots."""
        described = []
        for name, value in self.params.items():
            if isinstance(value, list):
                text = ", ".join(str(item) for item in value)
            else:
                text = str(value)
            described.append(f"{name}: {text}")

        return " · ".join(described)

    def describe_outcome(self) -> str:
        """Its error, or how many results it gave."""
        if self.error:
            return f"failed: {self.error}"
        if self.results == 1:
            return "1 result"

        return f"{self.results} results"


class TaskReport(BaseModel):
    round: int
    target: str
    task: str
    steps: list[StepReport]
    answer: str
    stopped: str | None


class AgentReport(BaseModel):
    found: Found

    tasks: list[TaskReport]


class Stats(BaseModel):
    rounds: int
    tools_run: int
    results: int
    """Each name, type and value once."""

    tokens: int


class Report(BaseModel):
    """What a search did and found, for every format: its own shape, so that
    it does not change with the classes of the agents."""
    request: str
    created_at: datetime
    answer: Answer
    planner: list[Round]
    agents: dict[str, AgentReport]
    stats: Stats

    @classmethod
    def from_search(cls, search: "SearchResult") -> Self:
        evaluation = search.evaluation
        return cls(
            request=search.request,
            created_at=datetime.now(UTC),
            answer=Answer(
                text=evaluation.answer,
                achieved=evaluation.is_achieved,
                missing=evaluation.missing,
            ),
            planner=_build_rounds(search),
            agents=_build_agents(search),
            stats=_build_stats(search),
        )


def _build_rounds(search: "SearchResult") -> list[Round]:
    rounds = []
    for number, evaluation in enumerate(search.evaluations, start=1):
        tasks = []
        for task_result in search.tasks:
            if task_result.round != number:
                continue

            task = task_result.task
            planned = PlannedTask(
                agent=task.agent,
                target=task.target,
                task=task.objective,
            )
            tasks.append(planned)

        rounds.append(
            Round(
                round=number,
                tasks=tasks,
                evaluation=Evaluation(
                    achieved=evaluation.is_achieved,
                    missing=evaluation.missing,
                ),
            ),
        )

    return rounds


def _build_agents(search: "SearchResult") -> dict[str, AgentReport]:
    """In the order the agents first ran."""
    by_agent: dict[str, list[TaskResult]] = {}
    for task_result in search.tasks:
        agent = task_result.task.agent
        if agent not in by_agent:
            by_agent[agent] = []
        by_agent[agent].append(task_result)

    agents = {}
    for agent, tasks in by_agent.items():
        agents[agent] = AgentReport(
            found=_collect_found(tasks),
            tasks=[_build_task(task) for task in tasks],
        )

    return agents


def _collect_found(tasks: list["TaskResult"]) -> Found:
    """Sorted by name and type, with each value once."""
    values: dict[tuple[str, str], list[str]] = {}
    for item in _list_items(tasks):
        key = (item.name, item.type)
        if key not in values:
            values[key] = []
        if item.value not in values[key]:
            values[key].append(item.value)

    found: Found = {}
    for name, type_ in sorted(values):
        if name not in found:
            found[name] = {}
        found[name][type_] = values[(name, type_)]

    return found


def _build_task(task_result: "TaskResult") -> TaskReport:
    result = task_result.result
    return TaskReport(
        round=task_result.round,
        target=task_result.task.target,
        task=task_result.task.objective,
        steps=[_build_step(step) for step in result.steps],
        answer=result.answer,
        stopped=result.error,
    )


def _build_step(step: "Step") -> StepReport:
    run = step.result
    return StepReport(
        tool=run.tool,
        reason=step.reason,
        params=run.params,
        results=len(run.results),
        error=run.error,
        seen=step.seen,
        leads=step.leads,
    )


def _build_stats(search: "SearchResult") -> Stats:
    tools_run = 0
    for task_result in search.tasks:
        tools_run += len(task_result.result.steps)

    results = set()
    for item in _list_items(search.tasks):
        results.add((item.name, item.type, item.value))

    return Stats(
        rounds=len(search.evaluations),
        tools_run=tools_run,
        results=len(results),
        tokens=search.tokens,
    )


def _list_items(tasks: list["TaskResult"]) -> list[Item]:
    """Every result of every tool the tasks ran, in order."""
    items = []
    for task_result in tasks:
        for step in task_result.result.steps:
            items += step.result.results

    return items
