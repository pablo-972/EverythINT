from pydantic import BaseModel

from core.models.findings import Finding
from core.utils.lists import unique


class Task(BaseModel):
    # The model writes the agent and the target. The code sets the rest, which
    # is not in the schema of the plan.
    agent: str
    target: str
    others: list[str] = []
    """The targets of the other tasks of its round: the agent ignores what
    the request asks about them."""

    missing: str = ""
    """What the last evaluation found missing, from round 2."""


class AgentResult(BaseModel):
    findings: list[Finding]
    """What it remembered of its target, and then what its tools found, in
    order."""

    answer: str
    """What the model saw in each step, in order, or what it knows if it
    looked nothing up. If it failed, the results it could not look at."""

    is_checked: bool = True
    """False if the model answered with what it knows, without any result."""

    leads: list[str]
    """The ones it did not look into before it stopped."""

    error: str | None = None
    """Why it stopped early. What it found until then is kept."""

    tokens: int

    @property
    def has_results(self) -> bool:
        return any(finding.result.results for finding in self.findings)


class TaskResult(BaseModel):
    task: Task
    round: int
    result: AgentResult


class Evaluation(BaseModel):
    # Before the verdict, so that the model thinks before it gives it.
    missing: str
    is_achieved: bool


class SearchResult(BaseModel):
    request: str
    tasks: list[TaskResult]
    evaluations: list[Evaluation]
    """One per round."""

    tokens: int
    """Of the planner and the agents."""

    @property
    def answer(self) -> str:
        """What the agents answered, a line per target."""
        by_target: dict[str, list[TaskResult]] = {}
        for task_result in self.tasks:
            target = task_result.task.target
            by_target.setdefault(target, []).append(task_result)

        lines = []
        for target, task_results in by_target.items():
            answer = _join_answers(task_results)
            if answer and len(by_target) > 1:
                answer = f"{target}: {answer}"
            if answer:
                lines.append(answer)

        return "\n".join(lines)

    @property
    def is_checked(self) -> bool:
        """Whether every answer comes from results: the last one of each
        agent on each target counts."""
        last = {}
        for task_result in self.tasks:
            task = task_result.task
            last[(task.agent, task.target)] = task_result.result.is_checked

        return all(last.values())

    @property
    def evaluation(self) -> Evaluation:
        """The last one."""
        return self.evaluations[-1]


def _join_answers(task_results: list[TaskResult]) -> str:
    """Those of one target, each once. If some task found something, the ones
    that did not add nothing."""
    results = [task_result.result for task_result in task_results]
    with_results = [result for result in results if result.has_results]
    if with_results:
        results = with_results

    return " ".join(unique(result.answer for result in results)).strip()
