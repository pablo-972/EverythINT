from pathlib import Path
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from config.paths import (
    CONFIG_PATH,
    ENV_FILE_PATH,
    ROOT_PATH,
)
from config.settings import (
    DEFAULT_LOG_LEVEL,
    ENV_NESTED_DELIMITER,
    ENV_PREFIX,
)
from core.settings.base import SettingsSection
from core.settings.schema.agent import AgentSettings, BudgetSettings
from core.settings.schema.ai import (
    ModelsSettings,
    ProviderSettings,
    build_default_providers,
)
from core.settings.schema.db import Neo4jSettings
from core.settings.schema.tools import NetworkSettings, ToolsSettings


LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class LogSettings(SettingsSection):
    level: LogLevel = DEFAULT_LOG_LEVEL
    """Minimum level of the lines written to stderr and the log file."""


class PathsSettings(SettingsSection):
    prompts_dir: Path | None = None
    """Folder whose prompt templates replace the built-in ones by name.
    Relative to the project root."""

    @field_validator("prompts_dir")
    @classmethod
    def resolve_from_root(cls, value: Path | None) -> Path | None:
        if value is None or value.is_absolute():
            return value

        return ROOT_PATH / value


class Settings(BaseSettings):
    """Effective EverythINT configuration."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        toml_file=CONFIG_PATH,
        # .env may hold variables of other programs (docker-compose).
        dotenv_filtering="match_prefix",
        extra="forbid",
        frozen=True,
        nested_model_default_partial_update=True,
        use_attribute_docstrings=True,
    )

    log: LogSettings = LogSettings()
    """Logging."""

    paths: PathsSettings = PathsSettings()
    """Local folders."""

    providers: dict[str, ProviderSettings] = Field(
        default_factory=build_default_providers,
    )
    """OpenAI-compatible model providers, by name."""

    models: ModelsSettings = ModelsSettings()
    """Model of each agent role."""

    agent: AgentSettings = AgentSettings()
    """Agent loop."""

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
        """Highest first: CLI overrides, environment, .env, evint.toml."""
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            TomlConfigSettingsSource(settings_cls),
        )

    @model_validator(mode="after")
    def check_model_providers(self) -> Self:
        for role, model in self.models.roles().items():
            if model.provider not in self.providers:
                defined = ", ".join(sorted(self.providers)) or "none"
                raise ValueError(
                    f'models.{role}: unknown provider "{model.provider}" '
                    f"(defined: {defined})",
                )

        return self
