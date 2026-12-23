from typing import Any

from pydantic import BaseModel, ConfigDict


# The parameters a model filled, already validated.
Params = dict[str, Any]


class Item(BaseModel):
    """What is known of a name: test.example.com, a, 192.0.2.1."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    type: str
    value: str


class ToolResult(BaseModel):
    """What every tool returns, also when it fails."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    tool: str
    params: Params
    results: list[Item] = []
    error: str | None = None


def sort_lists(params: Params) -> Params:
    """The same params, with their lists sorted, so that the order does not
    count."""
    sorted_params = {}
    for key, value in params.items():
        if isinstance(value, list):
            sorted_params[key] = sorted(value)
        else:
            sorted_params[key] = value

    return sorted_params
