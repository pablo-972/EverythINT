import argparse
from unittest.mock import AsyncMock

import pytest

from cli.commands.models import pull_command, remove_command
from tests.support.builders import load_defaults


@pytest.fixture(autouse=True)
def settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cli.commands.models.load_settings", load_defaults)


class TestPullCommand:
    @pytest.mark.parametrize(
        ("pulled", "expected"),
        [
            (["a:latest"], "pulled: a:latest"),
            ([], "every model is already in Ollama"),
        ],
    )
    def test_says_what_it_pulled(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        pulled: list[str],
        expected: str,
    ) -> None:
        # Arrange
        mock = AsyncMock(return_value=pulled)
        monkeypatch.setattr("core.setup.local_models.pull_models", mock)

        # Act
        pull_command(argparse.Namespace())

        # Assert
        assert expected in capsys.readouterr().out


class TestRemoveCommand:
    @pytest.mark.parametrize(
        ("removed", "expected"),
        [
            (["a:latest"], "removed: a:latest\n"),
            ([], "none of them is in Ollama\n"),
        ],
    )
    def test_says_what_it_removed(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        removed: list[str],
        expected: str,
    ) -> None:
        # Arrange
        mock = AsyncMock(return_value=removed)
        monkeypatch.setattr("core.setup.local_models.remove_models", mock)

        # Act
        remove_command(argparse.Namespace(models=["a"]))

        # Assert
        assert capsys.readouterr().out == expected
