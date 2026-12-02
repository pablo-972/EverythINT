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

from config.project import (
    CONFIG_PATHS,
    ENV_FILE_PATH,
    ENV_NESTED_DELIMITER,
    ENV_PREFIX,
)
from config.sections.ai import (
    DEFAULT_PROVIDERS,
    BudgetSettings,
    InvestigationSettings,
    ModelSettings,
    ProviderSettings,
)
from config.sections.db import Neo4jSettings
from config.sections.log import LogSettings
from config.sections.tools import NetworkSettings, ToolsSettings
from core.exceptions import ConfigError


class Settings(BaseSettings):
    """Effective EverythINT configuration."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        toml_file=CONFIG_PATHS,
        # .env may hold variables of other programs (docker-compose).
        dotenv_filtering="match_prefix",
        extra="forbid",
        frozen=True,
        nested_model_default_partial_update=True,
        use_attribute_docstrings=True,
    )

    log: LogSettings = LogSettings()
    """Logging."""

    model: ModelSettings = ModelSettings()
    """Language model."""

    providers: dict[str, ProviderSettings] = Field(default_factory=dict)
    """Connection to each model provider, by its LiteLLM prefix."""

    investigation: InvestigationSettings = InvestigationSettings()
    """Limits of the exploration."""

    budget: BudgetSettings = BudgetSettings()
    """Stop criteria of an investigation."""

    tools: ToolsSettings = ToolsSettings()
    """Data collection tools."""

    network: NetworkSettings = NetworkSettings()
    """Outgoing network traffic of tools."""

    neo4j: Neo4jSettings = Neo4jSettings()
    """Graph database."""

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Highest first: CLI overrides, environment, .env, the TOML files,
        and the built-in providers, so that changing one of their options
        keeps the rest."""
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            _TomlFilesSource(settings_cls, deep_merge=True),
            InitSettingsSource(settings_cls, {"providers": DEFAULT_PROVIDERS}),
        )


class _TomlFilesSource(TomlConfigSettingsSource):
    """The user's TOML files. An invalid one is named in the error."""

    def _read_file(self, file_path: Path | Traversable) -> dict[str, Any]:
        try:
            return super()._read_file(file_path)
        except tomllib.TOMLDecodeError as exc:
            message = f"invalid TOML file: {file_path}: {exc}"
            raise ConfigError(message) from exc
