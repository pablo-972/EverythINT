from collections.abc import Awaitable, Callable

from pydantic import BaseModel, Field

from core.ai.agents.models import AgentResult


class Task(BaseModel):
    agent: str
    target: str
    missing: str = ""
    """What the last evaluation found missing, set by the code from round 2.
    It is not in the schema of the plan: the model never writes it."""


class Plan(BaseModel):
    tasks: list[Task]


class TaskResult(BaseModel):
    task: Task
    round: int
    result: AgentResult


class Evaluation(BaseModel):
    answer: str = Field(max_length=2000)
    is_achieved: bool
    missing: str = Field(max_length=500)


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
