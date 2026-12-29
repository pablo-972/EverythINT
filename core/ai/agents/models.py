from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel

from core.db.memory import Recollection
from core.tools.contract.models import ToolResult
from core.tools.contract.tool import Tool


@dataclass(frozen=True)
class Agent:
    name: str
    description: str
    """What it finds and what its target is, for the planner."""

    tools: tuple[Tool, ...]
    clean_target: Callable[[str], str]
    """Raises ValueError if it cannot investigate that."""


class Step(BaseModel):
    """One turn of the loop: why the model chose the tool, what the tool
    returned, and what the model saw in it."""

    reason: str
    result: ToolResult
    seen: str = ""
    leads: list[str] = []


class AgentResult(BaseModel):
    steps: list[Step]
    recalled: list[Recollection] = []
    """What it started from: results of earlier searches on its target."""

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
