import tomllib
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from config.sections.ai import (
    AgentSettings,
    PlannerSettings,
    ProviderSettings,
)
from config.sections.log import LogSettings
from config.sections.path import (
    CONFIG_PATHS,
    DEFAULT_CONFIG_PATHS,
    ENV_FILE_PATH,
)
from config.sections.tools import NetworkSettings, ToolsSettings
from core.exceptions import ConfigError


ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        toml_file=DEFAULT_CONFIG_PATHS + CONFIG_PATHS,
        # docker-compose shares the same .env.
        dotenv_filtering="match_prefix",
        extra="forbid",
        frozen=True,
        use_attribute_docstrings=True,
    )

    log: LogSettings
    providers: dict[str, ProviderSettings]
    planner: PlannerSettings
    agents: dict[str, AgentSettings]
    network: NetworkSettings
    tools: ToolsSettings

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Highest precedence first."""
        return (
            env_settings,
            dotenv_settings,
            _TomlFilesSource(settings_cls, deep_merge=True),
        )


class _TomlFilesSource(TomlConfigSettingsSource):
    """Names the invalid file in the error."""

    def _read_file(self, file_path: Path | Traversable) -> dict[str, Any]:
        try:
            return super()._read_file(file_path)
        except tomllib.TOMLDecodeError as exc:
            message = f"invalid TOML file: {file_path}: {exc}"
            raise ConfigError(message) from exc
