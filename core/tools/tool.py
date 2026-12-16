from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict

from config.sections.base import SettingsSection
from config.sections.tools import ToolsSettings
from core.exceptions import ToolError
from core.tools.network import Network
from core.tools.schema import read_function
from core.utils.logger import get_logger


logger = get_logger(__name__)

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


ToolFunction = Callable[..., Awaitable[list[Item]]]


@dataclass(frozen=True)
class Tool:
    """Made by @tool from a function: its name, its docstring and the types
    of its parameters are what the model sees."""
    name: str
    description: str
    params: type[BaseModel]
    """Validates what the model fills; its JSON schema is what it follows."""

    function: ToolFunction
    given: dict[str, type]
    """The parameters the code gives, by name: the Network and the section
    of tools.toml of the tool, when it takes them."""

    async def run(
        self,
        params: Params,
        network: Network,
        tool_settings: ToolsSettings,
    ) -> ToolResult:
        """Run it with the parameters of the model. A failure becomes the
        error of the result, so that the agent sees it and goes on."""
        arguments = self._give(network, tool_settings)
        arguments.update(params)
        try:
            results = await self.function(**arguments)
        except ToolError as exc:
            return self._result(params, exc.results, error=str(exc))
        # Any other failure is a bug of the tool, but the agent goes on.
        except Exception as exc:
            logger.exception("tool %s failed", self.name)
            return self._result(params, [], error=f"unexpected error: {exc}")

        return self._result(params, results)

    def _give(
        self,
        network: Network,
        tool_settings: ToolsSettings,
    ) -> dict[str, Any]:
        arguments: dict[str, Any] = {}
        for param_name, param_type in self.given.items():
            if issubclass(param_type, SettingsSection):
                arguments[param_name] = tool_settings.section_of(param_type)
            else:
                arguments[param_name] = network

        return arguments

    def _result(
        self,
        params: Params,
        results: list[Item],
        *,
        error: str | None = None,
    ) -> ToolResult:
        return ToolResult(
            tool=self.name,
            params=params,
            results=results,
            error=error,
        )


def tool(function: ToolFunction) -> Tool:
    """Turn an async function into a tool: its docstring says what it does,
    with an Args section for every parameter the model fills."""
    description, params, given = read_function(function)
    return Tool(function.__name__, description, params, function, given)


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
