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
from core.tools.base.scope import find_scope
from core.utils.logger import get_logger


logger = get_logger(__name__)

ToolFunction = Callable[..., Awaitable[list[Item]]]


# What the code gives every tool, apart from the parameters of the model.
CLIENT_PARAM = "client"
SETTINGS_PARAM = "settings"

# "name: text" in the Args section of a docstring.
ARG_LINE = re.compile(r"(\w+): (.*)")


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
        settings = getattr(tools, self.name)
        try:
            results = await self.function(client, settings, **params)
        except ToolError as exc:
            return ToolResult(
                tool=self.name,
                params=params,
                results=exc.results,
                error=str(exc),
            )
        # Any other failure is a bug of the tool, but the agent goes on.
        except Exception as exc:
            logger.exception("tool %s failed", self.name)
            error = f"unexpected error: {exc}"
            return ToolResult(tool=self.name, params=params, error=error)

        return ToolResult(tool=self.name, params=params, results=results)

    def is_inside(self, params: Params, target: str) -> bool:
        """Whether every parameter marked with InScope stays inside the
        target."""
        for key, field in self.params.model_fields.items():
            scope, is_list = find_scope(field)
            if scope is None:
                continue

            values = params[key] if is_list else [params[key]]
            if not all(scope.check(value, target) for value in values):
                return False

        return True


def tool(function: ToolFunction) -> Tool:
    """Turn an async function into a tool. Its first parameters are the HTTP
    client and its section of tools.toml, and its docstring has what it does
    and an Args section with every other parameter."""
    description, param_descriptions = _read_docstring(function)
    hints = get_type_hints(function, include_extras=True)
    hints.pop("return", None)
    for given in (CLIENT_PARAM, SETTINGS_PARAM):
        if hints.pop(given, None) is None:
            raise TypeError(f"{function.__name__}: no {given} parameter")

    if function.__name__ not in ToolsSettings.model_fields:
        raise TypeError(f"{function.__name__}: no [tools.{function.__name__}]")

    missing = sorted(hints.keys() - param_descriptions.keys())
    if missing:
        raise TypeError(f"{function.__name__}: no description of {missing}")

    unknown = sorted(param_descriptions.keys() - hints.keys())
    if unknown:
        raise TypeError(f"{function.__name__}: Args has no parameter {unknown}")

    signature = inspect.signature(function)
    fields: dict[str, Any] = {
        name: (hint, _get_default(signature.parameters[name]))
        for name, hint in hints.items()
    }
    params: type[BaseModel] = create_model(
        f"{function.__name__}_params",
        __config__=ConfigDict(extra="forbid", frozen=True),
        **fields,
    )
    return Tool(
        name=function.__name__,
        description=description,
        params=params,
        param_descriptions=param_descriptions,
        function=function,
    )


def _read_docstring(function: ToolFunction) -> tuple[str, dict[str, str]]:
    text = inspect.cleandoc(function.__doc__ or "")
    description, _, args = text.partition("\n\nArgs:\n")
    if not description:
        raise TypeError(f"{function.__name__}: no docstring")

    descriptions: dict[str, str] = {}
    name = ""
    for line in args.splitlines():
        match = ARG_LINE.fullmatch(line.strip())
        # A new parameter is indented once, its next lines twice.
        if match and not line.startswith("        "):
            name = match[1]
            descriptions[name] = match[2]
        elif name:
            descriptions[name] += f" {line.strip()}"

    return " ".join(description.split()), descriptions


def _get_default(parameter: inspect.Parameter) -> Any:
    if parameter.default is inspect.Parameter.empty:
        return ...

    return parameter.default
