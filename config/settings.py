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
from pydantic_settings.sources import ConfigFileSourceType

from config.sections.ai import (
    AgentSettings,
    ModelSettings,
    PlannerSettings,
    ProviderSettings,
)
from config.sections.log import LogSettings
from config.sections.path import (
    CONFIG_FILES,
    DEFAULTS_PATH,
    ENV_FILE_PATH,
    USER_PATH,
)
from config.sections.tools import NetworkSettings, ToolsSettings
from core.exceptions import ConfigError


ENV_PREFIX = "EVINT_"
ENV_NESTED_DELIMITER = "__"

# Written whole: a later file replaces them, not merged key by key. The
# options of a model depend on its provider, and those of Ollama must not
# reach another one.
REPLACED_KEYS = ("options",)


def _list_toml_files() -> list[Path]:
    """The defaults first, so that the user's files change them. A user file
    that does not exist is skipped."""
    files = []
    for folder in (DEFAULTS_PATH, USER_PATH):
        for name in CONFIG_FILES:
            files.append(folder / name)

    return files


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=ENV_PREFIX,
        env_nested_delimiter=ENV_NESTED_DELIMITER,
        env_file=ENV_FILE_PATH,
        env_file_encoding="utf-8",
        toml_file=_list_toml_files(),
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

    def provider_of(self, model: ModelSettings) -> ProviderSettings:
        """Its section of [providers], or LiteLLM's defaults without one."""
        return self.providers.get(model.provider, ProviderSettings())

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
            _TomlFilesSource(settings_cls),
        )


class _TomlFilesSource(TomlConfigSettingsSource):
    """Merges the files with the rule of _merge, and names the invalid file in
    the error."""
    def _read_files(
        self,
        files: ConfigFileSourceType | None,
        deep_merge: bool = False,
    ) -> dict[str, Any]:
        merged: dict[str, Any] = {}
        for file_path in self._existing_files(files):
            _merge(merged, self._read_file(file_path))

        return merged

    def _read_file(self, file_path: Path | Traversable) -> dict[str, Any]:
        try:
            return super()._read_file(file_path)
        except tomllib.TOMLDecodeError as exc:
            message = f"invalid TOML file: {file_path}: {exc}"
            raise ConfigError(message) from exc


def _merge(base: dict[str, Any], update: dict[str, Any]) -> None:
    """Put update over base: tables merged key by key, except REPLACED_KEYS,
    and the rest replaced."""
    for key, value in update.items():
        current = base.get(key)
        can_merge = key not in REPLACED_KEYS and isinstance(value, dict)
        if can_merge and isinstance(current, dict):
            _merge(current, value)
        else:
            base[key] = value
