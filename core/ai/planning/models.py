from collections.abc import Awaitable, Callable
from typing import Self

from pydantic import BaseModel, Field, model_validator

from core.ai.agents.loop.models import AgentResult


class Task(BaseModel):
    agent: str
    target: str
    objective: str = Field(max_length=500)


class Plan(BaseModel):
    tasks: list[Task]

    @model_validator(mode="after")
    def check_tasks(self) -> Self:
        """Two tasks of one agent on one target would repeat its searches."""
        seen = set()
        for task in self.tasks:
            pair = (task.agent, task.target)
            if pair in seen:
                message = "one task per agent and target: join their objectives"
                raise ValueError(message)
            seen.add(pair)

        return self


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
