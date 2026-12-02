import json

import pytest

from cli.dispatch import run_command
from cli.parser import build_parser
from tests.conftest import ConfigWriter


def run(*argv: str) -> None:
    run_command(build_parser().parse_args(list(argv)))


def test_config_show_masks_secrets(
    write_config: ConfigWriter,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_config("[investigation]\nmax_depth = 4\n")
    monkeypatch.setenv("EVINT_TOOLS__SHODAN__API_KEY", "very-secret")

    run("config", "show")

    output = capsys.readouterr()
    assert "very-secret" not in output.out + output.err
    shown = json.loads(output.out)
    assert shown["investigation"]["max_depth"] == 4
    assert shown["tools"]["shodan"]["api_key"] == "**********"


def test_config_check_reports_tools_missing_keys(
    capsys: pytest.CaptureFixture[str],
) -> None:
    run("config", "check")

    output = capsys.readouterr().out
    assert "configuration is valid" in output
    assert "EVINT_TOOLS__SHODAN__API_KEY" in output


def test_log_level_option_overrides_config(
    write_config: ConfigWriter,
    capsys: pytest.CaptureFixture[str],
) -> None:
    write_config('[log]\nlevel = "ERROR"\n')

    run("--log-level", "debug", "config", "show")

    assert json.loads(capsys.readouterr().out)["log"]["level"] == "DEBUG"
