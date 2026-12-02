from pathlib import Path

import httpx
import pytest

from cli.commands import tool as tool_command
from cli.dispatch import run_command
from cli.parser import build_parser
from config.sections.tools import NetworkSettings
from core.tools import run as run_module
from tests.fake_web import FakeWeb, saved_answer


def run_fake(
    web: FakeWeb,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    def build_fake_client(network: NetworkSettings) -> httpx.AsyncClient:
        return web.client()

    monkeypatch.setattr(run_module, "build_client", build_fake_client)
    monkeypatch.setattr(tool_command, "LOG_PATH", tmp_path)
    run_command(build_parser().parse_args(["tool", "crtsh", "example.com"]))


def test_tool_prints_its_results_as_a_table(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    web = FakeWeb(saved_answer("crtsh_example_com.json"))

    run_fake(web, monkeypatch, tmp_path)

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["name", "first_seen", "last_seen"]
    assert lines[1].split() == ["dev.example.com", "2016-07-14", "2016-07-14"]
    assert lines[-1] == "7 results"


def test_tool_without_results_says_so(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    run_fake(FakeWeb(httpx.Response(200, json=[])), monkeypatch, tmp_path)

    assert capsys.readouterr().out == "0 results\n"
