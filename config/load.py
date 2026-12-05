from typing import Any, get_args

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from config.sections.path import DEFAULT_CONFIG_PATHS
from config.settings import Settings
from core.exceptions import ConfigError


def load_settings() -> Settings:
    for path in DEFAULT_CONFIG_PATHS:
        if not path.is_file():
            raise ConfigError(f"missing {path.name}: it has the defaults")

    try:
        return Settings()
    except ValidationError as exc:
        raise ConfigError(format_validation_error(exc)) from exc


def format_validation_error(exc: ValidationError) -> str:
    lines = [_format_error_details(error) for error in exc.errors()]
    return "invalid configuration:\n" + "\n".join(f"  {line}" for line in lines)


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
            current = field.annotation if field else None
        else:
            # A dict of models: step into the type of its values.
            args = get_args(current)
            current = args[-1] if args else None

    if isinstance(current, type) and issubclass(current, BaseModel):
        return sorted(current.model_fields)

    return []
