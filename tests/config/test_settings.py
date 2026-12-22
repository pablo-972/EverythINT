from pathlib import Path

import pytest

from config.exceptions import ConfigError
from config.sections.ai import ProviderSettings
from tests.support.builders import load_defaults, make_agent_settings


def write(folder: Path, text: str) -> Path:
    path = folder / "user.toml"
    path.write_text(text, encoding="utf-8")
    return path


class TestSettings:
    def test_a_user_file_only_changes_what_it_has(self, tmp_path: Path) -> None:
        # Arrange
        defaults = load_defaults()
        user_file = write(tmp_path, "[agents.domains]\nmax_steps = 9\n")

        # Act
        settings = load_defaults(user_file)

        # Assert
        assert settings.agents["domains"].max_steps == 9
        assert settings.agents["domains"].name == (
            defaults.agents["domains"].name
        )
        assert settings.planner == defaults.planner

    def test_another_provider_does_not_take_the_options_of_the_first(
        self,
        tmp_path: Path,
    ) -> None:
        # Arrange
        user_file = write(tmp_path, '[planner]\nname = "openai/gpt"\n')

        # Act
        planner = load_defaults(user_file).planner

        # Assert
        assert planner.options == {}
        assert planner.temperature is None
        assert planner.seed is None

    def test_another_model_of_the_provider_keeps_its_options(
        self,
        tmp_path: Path,
    ) -> None:
        # Arrange
        defaults = load_defaults()
        user_file = write(tmp_path, '[planner]\nname = "ollama_chat/other"\n')

        # Act
        planner = load_defaults(user_file).planner

        # Assert
        assert planner.name == "ollama_chat/other"
        assert planner.options == defaults.planner.options

    def test_the_environment_wins_over_the_files(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        user_file = write(tmp_path, '[log]\nlevel = "ERROR"\n')
        monkeypatch.setenv("EVINT_LOG__LEVEL", "DEBUG")

        # Act
        settings = load_defaults(user_file)

        # Assert
        assert settings.log.level == "DEBUG"

    def test_names_the_file_that_is_not_toml(self, tmp_path: Path) -> None:
        # Arrange
        user_file = write(tmp_path, "[log\n")

        # Act
        with pytest.raises(ConfigError) as raised:
            load_defaults(user_file)

        # Assert
        assert "invalid TOML file" in str(raised.value)
        assert "user.toml" in str(raised.value)


class TestProviderOf:
    def test_is_the_section_of_its_provider(self) -> None:
        # Arrange
        settings = load_defaults()

        # Act
        provider = settings.provider_of(settings.planner)

        # Assert
        assert provider is settings.providers["ollama_chat"]

    def test_is_empty_for_a_provider_without_section(self) -> None:
        # Arrange
        settings = load_defaults()
        model = make_agent_settings(name="openai/gpt")

        # Act
        provider = settings.provider_of(model)

        # Assert
        assert provider == ProviderSettings()
