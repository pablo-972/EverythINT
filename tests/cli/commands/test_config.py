import argparse
import json

import pytest
from pydantic import SecretStr

from cli.commands.config import check_config, show_config
from config.exceptions import ConfigError
from config.sections.ai import ProviderSettings
from tests.support.builders import load_defaults


class TestShowConfig:
    def test_masks_the_secrets(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Arrange
        provider = ProviderSettings(api_key=SecretStr("my-key"))
        changes = {"providers": {"openai": provider}}
        settings = load_defaults().model_copy(update=changes)
        module = "cli.commands.config"
        monkeypatch.setattr(f"{module}.load_settings", lambda: settings)

        # Act
        show_config(argparse.Namespace())

        # Assert
        output = capsys.readouterr().out
        assert "my-key" not in output
        assert json.loads(output)["providers"]["openai"]["api_key"]


class TestCheckConfig:
    def test_says_that_it_is_valid(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Arrange
        monkeypatch.setattr("cli.commands.config.load_settings", load_defaults)

        # Act
        check_config(argparse.Namespace())

        # Assert
        assert capsys.readouterr().out == "configuration is valid\n"

    def test_lets_the_error_go_up(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Arrange
        def fail() -> None:
            raise ConfigError("invalid")

        monkeypatch.setattr("cli.commands.config.load_settings", fail)

        # Act
        with pytest.raises(ConfigError):
            check_config(argparse.Namespace())

        # Assert
        assert capsys.readouterr().out == ""
