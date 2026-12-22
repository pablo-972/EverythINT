from pathlib import Path

import pytest
from pydantic import ValidationError

from config.exceptions import ConfigError
from config.load import format_validation_error, load_settings
from tests.support.builders import load_defaults


def load_invalid(folder: Path, text: str) -> ValidationError:
    path = folder / "user.toml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValidationError) as raised:
        load_defaults(path)

    return raised.value


class TestLoadSettings:
    def test_names_the_missing_file_of_the_defaults(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        monkeypatch.setattr("config.load.DEFAULTS_PATH", tmp_path)

        # Act
        with pytest.raises(ConfigError) as raised:
            load_settings()

        # Assert
        assert "missing config/defaults/evint.toml" in str(raised.value)


class TestFormatValidationError:
    def test_lists_the_keys_allowed_in_a_section(self, tmp_path: Path) -> None:
        # Arrange
        error = load_invalid(tmp_path, "[cache]\nmax_age = 1\n")

        # Act
        text = format_validation_error(error)

        # Assert
        assert 'unknown key "cache.max_age"' in text
        assert "(allowed: max_age_hours)" in text

    def test_lists_the_keys_allowed_in_an_agent(self, tmp_path: Path) -> None:
        # Arrange
        error = load_invalid(tmp_path, "[agents.domains]\nmax_step = 1\n")

        # Act
        text = format_validation_error(error)

        # Assert
        assert 'unknown key "agents.domains.max_step"' in text
        assert "max_steps" in text

    def test_says_where_an_invalid_value_is(self, tmp_path: Path) -> None:
        # Arrange
        error = load_invalid(tmp_path, '[planner]\nname = "qwen"\n')

        # Act
        text = format_validation_error(error)

        # Assert
        assert 'planner.name: must be "<provider>/<model>"' in text
