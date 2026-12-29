import argparse
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from cli.commands.search import run_search_command
from core.report.models import Report
from core.report.save import ReportFormat
from tests.support.builders import load_defaults, make_report


@pytest.fixture(autouse=True)
def searches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Where the full reports go, instead of .evint/."""
    folder = tmp_path / "searches"
    monkeypatch.setattr("cli.commands.search.SEARCHES_PATH", folder)
    return folder


@pytest.fixture(autouse=True)
def setup_logging(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """The search and the logs do nothing: the report is always the same."""
    module = "cli.commands.search"
    mock = Mock()
    monkeypatch.setattr(f"{module}.load_settings", load_defaults)
    monkeypatch.setattr(f"{module}.setup_logging", mock)
    monkeypatch.setattr(f"{module}.run_search", AsyncMock())
    monkeypatch.setattr(f"{module}.build_report", lambda search: make_report())
    return mock


def make_args(
    folder: Path,
    *,
    report_format: ReportFormat | None = None,
    log_level: str | None = None,
) -> argparse.Namespace:
    return argparse.Namespace(
        request="the IP",
        format=report_format,
        output=folder,
        log_level=log_level,
    )


class TestRunSearchCommand:
    def test_prints_the_report_and_saves_nothing_in_the_output(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Arrange
        output = tmp_path / "reports"

        # Act
        run_search_command(make_args(output))

        # Assert
        assert "192.0.2.1" in capsys.readouterr().out
        assert not output.exists()

    def test_always_saves_the_full_report(
        self,
        tmp_path: Path,
        searches: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Act
        run_search_command(make_args(tmp_path / "reports"))

        # Assert
        [path] = searches.iterdir()
        text = path.read_text(encoding="utf-8")
        assert Report.model_validate_json(text) == make_report()
        assert f"full report: {path}" in capsys.readouterr().out

    def test_says_where_it_saves_the_report(
        self,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        # Arrange
        output = tmp_path / "reports"

        # Act
        run_search_command(make_args(output, report_format=ReportFormat.CSV))

        # Assert
        [path] = output.iterdir()
        assert f"saved: {path}" in capsys.readouterr().out

    @pytest.mark.parametrize(
        ("option", "expected"),
        [(None, "INFO"), ("DEBUG", "DEBUG")],
    )
    def test_the_option_wins_over_the_level_of_the_settings(
        self,
        tmp_path: Path,
        setup_logging: Mock,
        option: str | None,
        expected: str,
    ) -> None:
        # Act
        run_search_command(make_args(tmp_path, log_level=option))

        # Assert
        assert setup_logging.call_args.kwargs["level"] == expected
