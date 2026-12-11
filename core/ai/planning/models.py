from collections.abc import Awaitable, Callable

from pydantic import BaseModel, Field

from core.ai.agents.loop import AgentResult


class Task(BaseModel):
    agent: str
    target: str
    objective: str = Field(max_length=500)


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
