"""Valid objects for the tests: each test only gives what it is about."""

from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic_settings import SettingsConfigDict

from config.paths import CONFIG_FILES, DEFAULTS_PATH
from config.sections.ai import AgentSettings, PlannerSettings
from config.settings import Settings
from core.models.findings import Finding
from core.models.results import Item, Params, ToolResult
from core.report.models import (
    AgentReport,
    Answer,
    Found,
    PlannedTask,
    Report,
    Round,
    RoundEvaluation,
    Stats,
    StepReport,
    TaskReport,
)


MODEL: dict[str, Any] = {
    "name": "ollama_chat/test",
    "max_tokens": 100,
    "retries": 1,
}


def load_files(*files: Path) -> Settings:
    """Settings from these files, never from the .env of the user."""

    class FileSettings(Settings):
        model_config = SettingsConfigDict(toml_file=files, env_file=None)

    return FileSettings()


def load_defaults(*user_files: Path) -> Settings:
    """The defaults of EvINT, changed by these files."""
    defaults = [DEFAULTS_PATH / name for name in CONFIG_FILES]
    return load_files(*defaults, *user_files)


def make_agent_settings(**changes: Any) -> AgentSettings:
    limits = {"max_steps": 5, "max_leads": 5, "max_result_lines": 10}
    return AgentSettings(**{**MODEL, **limits, **changes})


def make_planner_settings(**changes: Any) -> PlannerSettings:
    limits = {"max_tasks": 3, "max_rounds": 2}
    return PlannerSettings(**{**MODEL, **limits, **changes})


def make_item(
    value: str = "192.0.2.1",
    *,
    name: str = "example.com",
    type_: str = "a",
) -> Item:
    return Item(name=name, type=type_, value=value)


def make_result(
    *items: Item,
    tool: str = "lookup",
    params: Params | None = None,
    error: str | None = None,
) -> ToolResult:
    if params is None:
        params = {"names": ["example.com"]}

    return ToolResult(
        tool=tool,
        params=params,
        results=list(items),
        error=error,
    )


def make_finding(*items: Item, **result: Any) -> Finding:
    """Of a tool that ran in this task."""
    return Finding(result=make_result(*items, **result), reason="why")


def make_report(
    found: Found | None = None,
    *,
    achieved: bool = True,
    missing: str = "",
    checked: bool = True,
    steps: Iterable[StepReport] = (),
) -> Report:
    """One round with one task of the agent domains."""
    if found is None:
        found = {}

    task = TaskReport(
        round=1,
        target="example.com",
        missing="",
        steps=list(steps),
        answer="It has one address.",
        checked=checked,
        stopped=None,
    )
    planned = PlannedTask(agent="domains", target="example.com", missing="")
    evaluation = RoundEvaluation(achieved=achieved, missing=missing)
    return Report(
        request="the IP of example.com",
        created_at=datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC),
        answer=Answer(
            text="192.0.2.1",
            achieved=achieved,
            missing=missing,
            checked=checked,
        ),
        planner=[Round(round=1, tasks=[planned], evaluation=evaluation)],
        agents={"domains": AgentReport(found=found, tasks=[task])},
        stats=Stats(rounds=1, tools_run=1, results=1, tokens=1500),
    )
