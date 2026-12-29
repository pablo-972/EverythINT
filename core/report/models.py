from datetime import datetime

from pydantic import BaseModel

from core.models.results import Params


# Values by name and type, each once.
Found = dict[str, dict[str, list[str]]]


class Answer(BaseModel):
    text: str
    achieved: bool
    missing: str
    checked: bool
    """False if some of it is what a model knows, that no tool found."""


class PlannedTask(BaseModel):
    agent: str
    target: str
    missing: str
    """What the last evaluation found missing, from round 2."""


class RoundEvaluation(BaseModel):
    achieved: bool
    missing: str


class Round(BaseModel):
    round: int
    tasks: list[PlannedTask]
    evaluation: RoundEvaluation


class StepReport(BaseModel):
    tool: str
    remembered_at: datetime | None
    """When it ran, if its results are remembered from an earlier task."""

    reason: str
    params: Params
    results: int
    error: str | None
    seen: str
    leads: list[str]
    found: Found
    """All that the tool returned. The last one, since it can be very long."""


class TaskReport(BaseModel):
    round: int
    target: str
    missing: str
    steps: list[StepReport]
    answer: str
    checked: bool
    """False if the answer is what the model knows, without any result."""

    stopped: str | None


class AgentReport(BaseModel):
    found: Found
    tasks: list[TaskReport]


class Stats(BaseModel):
    rounds: int
    tools_run: int
    """Without what was remembered."""

    results: int
    """Each name, type and value once."""

    tokens: int


class Report(BaseModel):
    """What a search did and found, for every format: its own shape, so that
    it does not change with the classes of the agents. build_report() makes
    it."""

    request: str
    created_at: datetime
    answer: Answer
    planner: list[Round]
    agents: dict[str, AgentReport]
    stats: Stats
