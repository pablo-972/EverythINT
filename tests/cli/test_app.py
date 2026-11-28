import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from cli.app import app, run


runner = CliRunner()


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "evint.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_config_show_masks_secrets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = write_config(tmp_path, "[agent]\nmax_depth = 4\n")
    monkeypatch.setenv("EVINT_TOOLS__SHODAN__API_KEY", "very-secret")

    result = runner.invoke(app, ["--config", str(config), "config", "show"])

    assert result.exit_code == 0, result.output
    assert "very-secret" not in result.output
    shown = json.loads(result.stdout)
    assert shown["agent"]["max_depth"] == 4
    assert shown["tools"]["shodan"]["api_key"] == "**********"


def test_config_check_reports_tools_missing_keys(tmp_path: Path) -> None:
    config = write_config(tmp_path, "")

    result = runner.invoke(app, ["-c", str(config), "config", "check"])

    assert result.exit_code == 0, result.output
    assert "configuration is valid" in result.output
    assert "EVINT_TOOLS__SHODAN__API_KEY" in result.output


def test_log_level_option_overrides_config(tmp_path: Path) -> None:
    config = write_config(tmp_path, '[log]\nlevel = "ERROR"\n')

    result = runner.invoke(
        app,
        ["-c", str(config), "--log-level", "debug", "config", "show"],
    )

    assert json.loads(result.stdout)["log"]["level"] == "DEBUG"


def test_scan_requires_purpose_and_legal_basis() -> None:
    result = runner.invoke(app, ["scan", "example.com"])

    assert result.exit_code != 0
    assert "--purpose" in result.output


def test_run_prints_config_errors_as_error_lines(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    config = write_config(tmp_path, "[agent]\nmax_dept = 5\n")
    monkeypatch.setattr(
        "sys.argv",
        ["evint", "-c", str(config), "config", "check"],
    )

    with pytest.raises(SystemExit) as exit_info:
        run()

    assert exit_info.value.code == 1
    assert capsys.readouterr().err.startswith("error: invalid configuration")
