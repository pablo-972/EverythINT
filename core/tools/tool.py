import inspect
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, get_type_hints

import httpx
from pydantic import BaseModel, ConfigDict, create_model

from config.sections.tools import ToolsSettings
from core.exceptions import ToolError
from core.tools.base.result import Item, Params, ToolResult
from core.utils.logger import get_logger


logger = get_logger(__name__)

ToolFunction = Callable[..., Awaitable[list[Item]]]

# What the code gives every tool, apart from the parameters of the model.
CLIENT_PARAM = "client"
SETTINGS_PARAM = "settings"

# "name: text" in the Args section of a docstring. The next lines of a text
# are indented once more.
ARG_LINE = re.compile(r"(\w+): (.*)")
ARG_NEXT_LINE = " " * 8


@dataclass(frozen=True)
class Tool:
    """Made by @tool from a function: its name, its docstring and the types
    of its parameters are what the model sees."""
    name: str
    description: str
    params: type[BaseModel]
    param_descriptions: dict[str, str]
    function: ToolFunction

    async def run(
        self,
        params: Params,
        client: httpx.AsyncClient,
        tools: ToolsSettings,
    ) -> ToolResult:
        """Run it with the parameters of the model. A failure becomes the
        error of the result, so that the agent sees it and goes on."""
        settings = getattr(tools, self.name)
        try:
            results = await self.function(client, settings, **params)
        except ToolError as exc:
            return self._result(params, exc.results, error=str(exc))
        # Any other failure is a bug of the tool, but the agent goes on.
        except Exception as exc:
            logger.exception("tool %s failed", self.name)
            return self._result(params, [], error=f"unexpected error: {exc}")

        return self._result(params, results)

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
    """Turn an async function into a tool. Its first parameters are the HTTP
    client and its section of tools.toml, and its docstring has what it does
    and an Args section with every other parameter."""
    name = function.__name__
    description, param_descriptions = _read_docstring(function)
    hints = _read_param_types(function)
    _check_tool(name, hints, param_descriptions)

    return Tool(
        name=name,
        description=description,
        params=_build_params(function, hints),
        param_descriptions=param_descriptions,
        function=function,
    )


def _read_docstring(function: ToolFunction) -> tuple[str, dict[str, str]]:
    """What the tool does, and the text of each parameter in Args."""
    text = inspect.cleandoc(function.__doc__ or "")
    description, _, args = text.partition("\n\nArgs:\n")
    if not description:
        raise TypeError(f"{function.__name__}: no docstring")

    descriptions: dict[str, str] = {}
    current = ""
    for line in args.splitlines():
        match = ARG_LINE.fullmatch(line.strip())
        if match and not line.startswith(ARG_NEXT_LINE):
            current = match[1]
            descriptions[current] = match[2]
        elif current:
            descriptions[current] += f" {line.strip()}"

    return " ".join(description.split()), descriptions


def _read_param_types(function: ToolFunction) -> dict[str, Any]:
    """The types of the parameters the model fills: all but the client and
    the settings, which the code gives."""
    hints = get_type_hints(function, include_extras=True)
    hints.pop("return", None)
    for given in (CLIENT_PARAM, SETTINGS_PARAM):
        if hints.pop(given, None) is None:
            raise TypeError(f"{function.__name__}: no {given} parameter")

    return hints


def _check_tool(
    name: str,
    hints: dict[str, Any],
    descriptions: dict[str, str],
) -> None:
    """It has its section in tools.toml, and every parameter in Args and
    nothing else."""
    if name not in ToolsSettings.model_fields:
        raise TypeError(f"{name}: no [tools.{name}]")

    missing = sorted(hints.keys() - descriptions.keys())
    if missing:
        raise TypeError(f"{name}: no description of {missing}")

    unknown = sorted(descriptions.keys() - hints.keys())
    if unknown:
        raise TypeError(f"{name}: Args has no parameter {unknown}")


def _build_params(
    function: ToolFunction,
    hints: dict[str, Any],
) -> type[BaseModel]:
    """The class that validates what the model writes."""
    parameters = inspect.signature(function).parameters

    fields: dict[str, Any] = {}
    for param_name, param_type in hints.items():
        default = _get_default(parameters[param_name])
        fields[param_name] = (param_type, default)

    params: type[BaseModel] = create_model(
        f"{function.__name__}_params",
        __config__=ConfigDict(extra="forbid", frozen=True),
        **fields,
    )
    return params


def _get_default(parameter: inspect.Parameter) -> Any:
    """Its default value, or ..., which tells Pydantic that it is required."""
    if parameter.default is inspect.Parameter.empty:
        return ...

    return parameter.default
