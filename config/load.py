from typing import Any, get_args

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from config.sections.path import CONFIG_FILES, DEFAULTS_PATH
from config.settings import Settings
from core.exceptions import ConfigError


def load_settings() -> Settings:
    for name in CONFIG_FILES:
        if not (DEFAULTS_PATH / name).is_file():
            message = f"missing config/defaults/{name}: restore it with git"
            raise ConfigError(message)

    try:
        return Settings()
    except ValidationError as exc:
        raise ConfigError(format_validation_error(exc)) from exc


def format_validation_error(exc: ValidationError) -> str:
    lines = ["invalid configuration:"]
    for error in exc.errors():
        lines.append(f"  {_format_error_details(error)}")

    return "\n".join(lines)


def _format_error_details(error: ErrorDetails) -> str:
    location = ".".join(str(part) for part in error["loc"])
    if error["type"] == "extra_forbidden":
        allowed = _allowed_keys(Settings, error["loc"][:-1])
        return f'unknown key "{location}" (allowed: {", ".join(allowed)})'

    message = error["msg"].removeprefix("Value error, ")
    if not location:
        return message

    return f"{location}: {message}"


def _allowed_keys(
    model: type[BaseModel],
    path: tuple[int | str, ...],
) -> list[str]:
    current: Any = model

    for part in path:
        if isinstance(current, type) and issubclass(current, BaseModel):
            field = current.model_fields.get(str(part))
            if field is None:
                return []
            
            current = field.annotation

        else:
            # A dict of models: step into the type of its values.
            args = get_args(current)
            if not args:
                return []
            
            current = args[-1]

    if isinstance(current, type) and issubclass(current, BaseModel):
        return sorted(current.model_fields)

    return []
