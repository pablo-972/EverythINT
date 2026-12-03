import tomllib
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    InitSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from config.sections.ai import (
    DEFAULT_PROVIDERS,
    AgentsSettings,
    ProviderSettings,
)
from config.sections.db import Neo4jSettings
from config.sections.log import LogSettings
from config.sections.path import CONFIG_PATHS, ENV_FILE_PATH
from core.exceptions import ConfigError


ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        toml_file=CONFIG_PATHS,
        # docker-compose shares the same .env.
        dotenv_filtering="match_prefix",
        extra="forbid",
        frozen=True,
        use_attribute_docstrings=True,
    )

    log: LogSettings = LogSettings()
    providers: dict[str, ProviderSettings] = Field(default_factory=dict)
    agents: AgentsSettings = AgentsSettings()
    neo4j: Neo4jSettings = Neo4jSettings()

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
            init_settings,
            env_settings,
            dotenv_settings,
            _TomlFilesSource(settings_cls, deep_merge=True),
            # Here and not as a default, so it merges with the user's values.
            InitSettingsSource(settings_cls, {"providers": DEFAULT_PROVIDERS}),
        )


class _TomlFilesSource(TomlConfigSettingsSource):
    """Names the invalid file in the error."""

    def _read_file(self, file_path: Path | Traversable) -> dict[str, Any]:
        try:
            return super()._read_file(file_path)
        except tomllib.TOMLDecodeError as exc:
            message = f"invalid TOML file: {file_path}: {exc}"
            raise ConfigError(message) from exc
