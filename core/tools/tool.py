from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, overload

from pydantic import BaseModel

from config.sections.base import SettingsSection
from config.sections.tools import ToolsSettings
from core.exceptions import ToolError
from core.models.results import Item, Params, ToolResult
from core.tools.gateways.browser import Browser
from core.tools.gateways.network import Network
from core.tools.schema import ToolFunction, read_function
from core.utils.logger import get_logger


logger = get_logger(__name__)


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
    """The parameters the code gives, by name: the Network, the Browser and
    the section of tools.toml of the tool, when it takes them."""

    program: str | None = None
    """The program it runs, such as subfinder. Without it, the agents go on
    without the tool."""

    @property
    def needs_browser(self) -> bool:
        return Browser in self.given.values()

    async def execute(
        self,
        params: Params,
        network: Network,
        browser: Browser,
        tool_settings: ToolsSettings,
    ) -> ToolResult:
        """Run it with the parameters of the model. A failure becomes the
        error of the result, so that the agent sees it and goes on."""
        arguments = self._give(network, browser, tool_settings)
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
        browser: Browser,
        tool_settings: ToolsSettings,
    ) -> dict[str, Any]:
        arguments: dict[str, Any] = {}
        for param_name, param_type in self.given.items():
            if issubclass(param_type, SettingsSection):
                arguments[param_name] = tool_settings.section_of(param_type)
            elif param_type is Browser:
                arguments[param_name] = browser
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


@overload
def tool(function: ToolFunction) -> Tool: ...


@overload
def tool(*, program: str) -> Callable[[ToolFunction], Tool]: ...


def tool(
    function: ToolFunction | None = None,
    *,
    program: str | None = None,
) -> Tool | Callable[[ToolFunction], Tool]:
    """Turn an async function into a tool: its docstring says what it does,
    with an Args section for every parameter the model fills. With program,
    @tool(program="subfinder"), for a tool that runs one."""
    if function is None:
        return lambda function: _build_tool(function, program)

    return _build_tool(function, program)


def _build_tool(function: ToolFunction, program: str | None) -> Tool:
    description, params, given = read_function(function)
    return Tool(
        function.__name__,
        description,
        params,
        function,
        given,
        program=program,
    )
