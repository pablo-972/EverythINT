import argparse
import io
import sys
from collections.abc import Callable
from unittest.mock import Mock

import pytest

from config.exceptions import ConfigError
from main import EXIT_INTERRUPTED, main


SetCommand = Callable[[Callable[..., None]], None]


@pytest.fixture
def set_command(monkeypatch: pytest.MonkeyPatch) -> SetCommand:
    """Choose what the command of the user does."""

    def set_run(run: Callable[..., None]) -> None:
        parser = Mock()
        parser.parse_args.return_value = argparse.Namespace(run=run)
        monkeypatch.setattr("main.build_parser", lambda: parser)

    return set_run


class TestMain:
    def test_shows_an_error_of_evint_as_one_line(
        self,
        set_command: SetCommand,
    ) -> None:
        # Arrange
        set_command(Mock(side_effect=ConfigError("invalid")))

        # Act
        with pytest.raises(SystemExit) as raised:
            main()

        # Assert
        assert raised.value.code == "error: invalid"

    def test_ends_with_its_code_when_it_is_interrupted(
        self,
        set_command: SetCommand,
    ) -> None:
        # Arrange
        set_command(Mock(side_effect=KeyboardInterrupt))

        # Act
        with pytest.raises(SystemExit) as raised:
            main()

        # Assert
        assert raised.value.code == EXIT_INTERRUPTED

    def test_prints_the_marks_of_the_report_to_a_windows_file(
        self,
        set_command: SetCommand,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        file = io.BytesIO()
        output = io.TextIOWrapper(file, encoding="cp1252")
        monkeypatch.setattr(sys, "stdout", output)
        set_command(lambda args: print("✓", end=""))

        # Act
        main()

        # Assert
        output.flush()
        assert file.getvalue().decode("utf-8") == "✓"
