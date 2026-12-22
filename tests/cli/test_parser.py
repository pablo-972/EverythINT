from pathlib import Path

import pytest

from cli.commands.config import check_config, show_config
from cli.commands.models import pull_command, remove_command
from cli.commands.search import run_search_command
from cli.parser import build_parser
from config.paths import REPORTS_PATH
from core.report.save import ReportFormat


class TestBuildParser:
    @pytest.mark.parametrize(
        ("arguments", "command"),
        [
            (["search", "find it"], run_search_command),
            (["config", "check"], check_config),
            (["config", "show"], show_config),
            (["models", "pull"], pull_command),
            (["models", "rm", "a"], remove_command),
        ],
    )
    def test_each_command_has_its_function(
        self,
        arguments: list[str],
        command: object,
    ) -> None:
        # Act
        args = build_parser().parse_args(arguments)

        # Assert
        assert args.run is command

    def test_search_only_saves_when_asked(self) -> None:
        # Act
        args = build_parser().parse_args(["search", "find it"])

        # Assert
        assert args.format is None
        assert args.output == REPORTS_PATH

    def test_search_takes_a_format_and_a_folder(self) -> None:
        # Arrange
        arguments = ["search", "find it", "-f", "stix", "-o", "out"]

        # Act
        args = build_parser().parse_args(arguments)

        # Assert
        assert args.format is ReportFormat.STIX
        assert args.output == Path("out")

    def test_the_log_level_takes_small_letters(self) -> None:
        # Arrange
        arguments = ["--log-level", "debug", "search", "find it"]

        # Act
        args = build_parser().parse_args(arguments)

        # Assert
        assert args.log_level == "DEBUG"

    def test_fails_without_a_command(self) -> None:
        # Act
        with pytest.raises(SystemExit) as raised:
            build_parser().parse_args([])

        # Assert
        assert raised.value.code == 2
