import inspect
import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, get_args, get_origin, get_type_hints

from pydantic import AfterValidator, BaseModel, ConfigDict, create_model

from core.exceptions import ToolError
from core.tools.domains.names import clean_domain, is_in_domain


# The parameters a model filled, already validated.
Params = dict[str, Any]

ToolFunction = Callable[..., Awaitable[list["Item"]]]

# "name: text" in the Args section of a docstring.
ARG_LINE = re.compile(r"(\w+): (.*)")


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


@dataclass(frozen=True)
class Tool:
    """Made by @tool from a function: its name, its docstring and the types
    of its parameters are what the model sees."""
    name: str
    description: str
    params: type[BaseModel]
    param_descriptions: dict[str, str]
    function: ToolFunction

    async def run(self, params: Params) -> ToolResult:
        try:
            results = await self.function(**params)
        except ToolError as exc:
            return ToolResult(tool=self.name, params=params, error=str(exc))

        return ToolResult(tool=self.name, params=params, results=results)

    def is_inside(self, params: Params, target: str) -> bool:
        """Whether every domain it asks about is the target or under it."""
        for key, field in self.params.model_fields.items():
            value = params[key]
            if _is_domain(field.metadata):
                names = [value]
            elif _is_domain_list(field.annotation):
                names = value
            else:
                continue

            if not all(is_in_domain(name, target) for name in names):
                return False

        return True


def tool(function: ToolFunction) -> Tool:
    """Turn an async function into a tool. Its docstring has what it does and
    an Args section with every parameter."""
    description, param_descriptions = _read_docstring(function)
    hints = get_type_hints(function, include_extras=True)
    hints.pop("return", None)

    missing = sorted(hints.keys() - param_descriptions.keys())
    if missing:
        raise TypeError(f"{function.__name__}: no description of {missing}")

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


def _is_domain(metadata: Sequence[Any]) -> bool:
    return any(
        isinstance(item, AfterValidator) and item.func is clean_domain
        for item in metadata
    )


def _is_domain_list(annotation: Any) -> bool:
    if get_origin(annotation) is not list:
        return False

    item = get_args(annotation)[0]
    return get_origin(item) is Annotated and _is_domain(item.__metadata__)
