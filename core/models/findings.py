from datetime import datetime

from pydantic import BaseModel

from core.models.results import ToolResult


class Finding(BaseModel):
    """A result of a tool, and what a model saw in it. The tool ran for this
    task, or the result is remembered from an earlier one."""

    result: ToolResult
    remembered_at: datetime | None = None
    """When it ran, if it is remembered."""

    reason: str = ""
    """Why the model chose the tool. The memory does not keep it."""

    request: str = ""
    """What the model was looking for: what it saw is only about that."""

    seen: str = ""
    leads: list[str] = []

    @property
    def is_remembered(self) -> bool:
        return self.remembered_at is not None
