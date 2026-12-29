from collections.abc import Callable
from dataclasses import dataclass

from core.tools.tool import Tool


@dataclass(frozen=True)
class Agent:
    name: str
    description: str
    """What it finds and what its target is, for the planner."""

    tools: tuple[Tool, ...]
    clean_target: Callable[[str], str]
    """Raises ValueError if it cannot investigate that."""
