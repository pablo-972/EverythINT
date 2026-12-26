from collections.abc import Awaitable, Callable

from pydantic import BaseModel

from core.ai.agents.models import AgentResult


class Task(BaseModel):
    agent: str
    target: str
    question: str
    """What the agent finds on its target. The agent sees it, not the
    request, which may also ask about other targets."""

    missing: str = ""
    """What the last evaluation found missing, set by the code from round 2.
    It is not in the schema of the plan: the model never writes it."""


class Plan(BaseModel):
    # Before the tasks, so that the model thinks before it writes them.
    reason: str
    tasks: list[Task]


class TaskResult(BaseModel):
    task: Task
    round: int
    result: AgentResult


class Evaluation(BaseModel):
    answer: str
    is_achieved: bool
    missing: str


# How the caller runs the agent of a task: the planner does not know their
# settings nor the HTTP client.
TaskRunner = Callable[[Task], Awaitable[AgentResult]]


class SearchResult(BaseModel):
    request: str
    tasks: list[TaskResult]
    evaluations: list[Evaluation]
    """One per round."""

    tokens: int
    """Of the planner and the agents."""

    @property
    def evaluation(self) -> Evaluation:
        """The last one, with the answer to the request."""
        return self.evaluations[-1]
