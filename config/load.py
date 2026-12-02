from typing import Any, get_args

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails

from config.settings import Settings
from core.exceptions import ConfigError


SettingsValues = dict[str, Any]


def load_settings(overrides: SettingsValues | None = None) -> Settings:
    """Build the settings. Precedence, highest first: overrides (CLI flags),
    environment variables, .env, the TOML files, defaults."""
    try:
        return Settings(**(overrides or {}))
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
            # A dict of models: this part is a key, step into the value type.
            args = get_args(current)
            current = args[-1] if args else None

    if isinstance(current, type) and issubclass(current, BaseModel):
        return sorted(current.model_fields)

    return []
