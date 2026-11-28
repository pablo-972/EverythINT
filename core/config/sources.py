import tomllib
from pathlib import Path
from typing import Any, get_args

from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails
from pydantic_settings import (
    BaseSettings,
    InitSettingsSource,
    PydanticBaseSettingsSource,
)

from core.config.paths import DEFAULT_CONFIG_PATH, ENV_FILE_PATH
from core.config.settings.root import Settings
from core.exceptions import ConfigError


SettingsValues = dict[str, Any]


def resolve_config_file(explicit: Path | None) -> Path | None:
    """Return the config file to load: the explicit one, else the default
    one if it exists, else none."""
    if explicit is not None:
        return explicit

    if DEFAULT_CONFIG_PATH.is_file():
        return DEFAULT_CONFIG_PATH

    return None


def load_settings(
    *,
    config_file: Path | None = None,
    overrides: SettingsValues | None = None,
    env_file: Path | None = ENV_FILE_PATH,
) -> Settings:
    """Build the settings. Precedence, highest first: overrides (CLI flags),
    environment variables, the .env file, the config file, defaults."""
    file_values = read_config_file(config_file) if config_file else {}
    settings_cls = _settings_with_file_values(file_values)

    try:
        loaded = settings_cls(_env_file=env_file, **(overrides or {}))
    except ValidationError as exc:
        raise ConfigError(format_validation_error(exc)) from exc

    # Hand back a plain Settings, not the helper subclass, so instances
    # compare equal and print as Settings. Values are already validated.
    return Settings.model_construct(
        _fields_set=loaded.model_fields_set,
        **dict(loaded),
    )


def read_config_file(path: Path) -> SettingsValues:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ConfigError(f"config file not found: {path}") from exc
    except OSError as exc:
        raise ConfigError(f"cannot read config file: {path}") from exc

    return parse_config_text(text, source=path)


def parse_config_text(text: str, *, source: Path) -> SettingsValues:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {source}: {exc}") from exc


def merge_values(
    base: SettingsValues,
    update: SettingsValues,
) -> SettingsValues:
    """Merge nested dictionaries. Values of `update` win."""
    merged = dict(base)
    for key, value in update.items():
        current = merged.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            merged[key] = merge_values(current, value)
        else:
            merged[key] = value

    return merged


def format_validation_error(exc: ValidationError) -> str:
    lines = [_format_error_details(error) for error in exc.errors()]
    return "invalid configuration:\n" + "\n".join(f"  {line}" for line in lines)


def _settings_with_file_values(values: SettingsValues) -> type[Settings]:
    class _FileSettings(Settings):
        @classmethod
        def settings_customise_sources(
            cls,
            settings_cls: type[BaseSettings],
            init_settings: PydanticBaseSettingsSource,
            env_settings: PydanticBaseSettingsSource,
            dotenv_settings: PydanticBaseSettingsSource,
            file_secret_settings: PydanticBaseSettingsSource,
        ) -> tuple[PydanticBaseSettingsSource, ...]:
            file_settings = InitSettingsSource(
                settings_cls,
                init_kwargs=values,
            )
            return (
                init_settings,
                env_settings,
                dotenv_settings,
                file_settings,
            )

    return _FileSettings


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
