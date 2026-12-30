import inspect
import re
from collections.abc import Awaitable, Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, create_model

from config.sections.base import SettingsSection
from core.models.results import Item
from core.tools.gateways.browser import Browser
from core.tools.gateways.network import Network


ToolFunction = Callable[..., Awaitable[list[Item]]]

# "name: text" in the Args section of a docstring.
ARG_LINE = re.compile(r"(\w+): (.*)")


def read_function(
    function: ToolFunction,
) -> tuple[str, type[BaseModel], dict[str, type]]:
    """Read a tool function: what it does, the class of the parameters the
    model fills, and the parameters the code gives."""
    name = function.__name__
    description, arg_texts = _read_docstring(function)
    model_params, given = _split_params(function)
    _check_args(name, model_params, arg_texts)
    params = _build_params(name, model_params, arg_texts)

    return description, params, given


def _read_docstring(function: ToolFunction) -> tuple[str, dict[str, str]]:
    """What the tool does, and the text of each parameter in Args."""
    if not function.__doc__:
        raise TypeError(f"{function.__name__}: no docstring")

    text = inspect.cleandoc(function.__doc__)
    description, _, args = text.partition("\n\nArgs:\n")
    # Other sections, such as Returns, come after a blank line.
    args, _, _ = args.partition("\n\n")

    arg_texts: dict[str, str] = {}
    current = ""
    # The indentation of the first parameter; its next lines have more.
    arg_indent = None
    for line in args.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        indent = len(line) - len(line.lstrip())
        if arg_indent is None:
            arg_indent = indent

        match = ARG_LINE.fullmatch(stripped)
        if match and indent == arg_indent:
            current = match[1]
            arg_texts[current] = match[2]
        elif current:
            arg_texts[current] += f" {stripped}"

    return " ".join(description.split()), arg_texts


def _split_params(
    function: ToolFunction,
) -> tuple[list[inspect.Parameter], dict[str, type]]:
    """The parameters the model fills, and those the code gives by their
    type: the Network, the Browser and the section of tools.toml of the tool."""
    model_params = []
    given = {}
    signature = inspect.signature(function, eval_str=True)
    for param in signature.parameters.values():
        if _is_given(param.annotation):
            given[param.name] = param.annotation
        else:
            model_params.append(param)

    return model_params, given


def _is_given(annotation: Any) -> bool:
    # Annotated and list[...] are not classes.
    if not isinstance(annotation, type):
        return False

    return issubclass(annotation, (Network, Browser, SettingsSection))


def _check_args(
    name: str,
    params: list[inspect.Parameter],
    arg_texts: dict[str, str],
) -> None:
    """Every parameter of the model is in Args, and nothing else."""
    names = {param.name for param in params}

    missing = sorted(names - arg_texts.keys())
    if missing:
        raise TypeError(f"{name}: no description of {missing}")

    unknown = sorted(arg_texts.keys() - names)
    if unknown:
        raise TypeError(f"{name}: Args has no parameter {unknown}")


def _build_params(
    name: str,
    params: list[inspect.Parameter],
    arg_texts: dict[str, str],
) -> type[BaseModel]:
    """The class that validates what the model writes. Its JSON schema, with
    the text of each parameter, is what the model follows."""
    fields: dict[str, Any] = {}
    for param in params:
        default = param.default
        # ... tells Pydantic that it is required.
        if default is param.empty:
            default = ...

        field = Field(default, description=arg_texts[param.name])
        fields[param.name] = (param.annotation, field)

    return create_model(
        f"{name}_params",
        __config__=ConfigDict(extra="forbid", frozen=True),
        **fields,
    )
