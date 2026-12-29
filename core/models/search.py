from pydantic import BaseModel

from core.models.findings import Finding


class Task(BaseModel):
    agent: str
    target: str
    question: str
    """What the agent finds on its target. The agent sees it, not the
    request, which may also ask about other targets."""

    missing: str = ""
    """What the last evaluation found missing, set by the code from round 2.
    It is not in the schema of the plan: the model never writes it."""


class AgentResult(BaseModel):
    findings: list[Finding]
    """What it remembered of its target, and then what its tools found, in
    order."""

    answer: str
    """What the model saw in each step, in order, or what it knows if it
    looked nothing up."""

    is_checked: bool = True
    """False if the model answered with what it knows, without any result."""

    leads: list[str]
    """The ones it did not look into before it stopped."""

    error: str | None = None
    """Why it stopped early. What it found until then is kept."""

    tokens: int


class TaskResult(BaseModel):
    task: Task
    round: int
    result: AgentResult


class Evaluation(BaseModel):
    answer: str
    is_achieved: bool
    missing: str


class SearchResult(BaseModel):
    request: str
    tasks: list[TaskResult]
    evaluations: list[Evaluation]
    """One per round."""

    tokens: int
    """Of the planner and the agents."""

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
        """The last one, with the answer to the request."""
        return self.evaluations[-1]
