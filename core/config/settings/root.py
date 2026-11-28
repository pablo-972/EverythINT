from pathlib import Path
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from core.config.base import SettingsSection
from core.config.paths import (
    ENV_FILE_PATH,
    LOG_DIR_NAME,
    ROOT_PATH,
    SQLITE_FILE_NAME,
    WORK_PATH,
)
from core.config.settings.agent import AgentSettings, BudgetSettings
from core.config.settings.ai import (
    ModelsSettings,
    ProviderSettings,
    build_default_providers,
)
from core.config.settings.db import Neo4jSettings
from core.config.settings.tools import NetworkSettings, ToolsSettings


# Environment variables
ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class LogSettings(SettingsSection):
    level: LogLevel = "INFO"
    """Minimum level of the lines written to stderr and the log file."""


class PathsSettings(SettingsSection):
    work_dir: Path = WORK_PATH
    """Folder for state, logs and caches. Relative to the project root."""

    prompts_dir: Path | None = None
    """Folder whose prompt templates replace the built-in ones by name."""

    @field_validator("work_dir", "prompts_dir")
    @classmethod
    def resolve_from_root(cls, value: Path | None) -> Path | None:
        if value is None or value.is_absolute():
            return value

        return ROOT_PATH / value

    @property
    def log_dir(self) -> Path:
        return self.work_dir / LOG_DIR_NAME

    @property
    def sqlite_path(self) -> Path:
        return self.work_dir / SQLITE_FILE_NAME


class Settings(BaseSettings):
    """Effective EverythINT configuration."""

    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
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
