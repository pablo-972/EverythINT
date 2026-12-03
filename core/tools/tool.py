import tomllib
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from importlib.resources import files
from typing import Any

from pydantic import BaseModel, ConfigDict, TypeAdapter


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
    params: dict[str, Any]
    results: list[Item] = []
    error: str | None = None


class ToolParams(BaseModel, ABC):
    model_config = ConfigDict(extra="forbid", frozen=True)

    @abstractmethod
    def is_inside(self, target: str) -> bool:
        """Whether it only asks about the target of the investigation."""


class ToolTexts(BaseModel):
    """The section of a tool in tools.toml."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    description: str
    params: dict[str, str]


TEXTS = TypeAdapter(dict[str, ToolTexts]).validate_python(
    tomllib.loads(files("core.tools").joinpath("tools.toml").read_text("utf-8")),
)


@dataclass(frozen=True)
class Tool[P: ToolParams]:
    name: str
    params: type[P]
    run: Callable[[P], Awaitable[ToolResult]]

    def __post_init__(self) -> None:
        if self.texts.params.keys() != self.params.model_fields.keys():
            raise ValueError(f"tools.toml: wrong parameters in [{self.name}]")

    @property
    def texts(self) -> ToolTexts:
        return TEXTS[self.name]
