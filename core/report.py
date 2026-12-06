import json
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from core.ai.planner import SearchResult, TaskResult
    from core.tools.base.result import ToolResult


class ReportFormat(StrEnum):
    JSON = "json"
    MD = "md"


def save_report(
    search: "SearchResult",
    report_format: ReportFormat,
    folder: Path,
) -> Path:
    """Write the search to a new file of the folder, named by its time, and
    return its path."""
    match report_format:
        case ReportFormat.JSON:
            text = search.model_dump_json(indent=2)
        case ReportFormat.MD:
            text = _render_markdown(search)

    time = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    path = folder / f"search-{time}.{report_format}"
    folder.mkdir(parents=True, exist_ok=True)

    # Written whole or not at all.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)
    return path


def _render_markdown(search: "SearchResult") -> str:
    evaluation = search.evaluation
    lines = [
        "# Search",
        "",
        f"**Request:** {search.request}",
        "",
        "## Answer",
        "",
        evaluation.answer,
    ]
    if evaluation.missing:
        lines += ["", f"**Missing:** {evaluation.missing}"]

    for task_result in search.tasks:
        lines += _render_task(task_result)

    lines += ["", "---", "", f"{search.tokens} tokens"]
    return "\n".join(lines) + "\n"


def _render_task(task_result: "TaskResult") -> list[str]:
    task = task_result.task
    result = task_result.result

    lines = [
        "",
        f"## {task.agent} on {task.target}",
        "",
        f"**Objective:** {task.objective}",
    ]
    if result.error:
        lines += ["", f"**Stopped:** {result.error}"]

    for step in result.steps:
        lines += _render_step(step)

    lines += ["", f"**Answer of the agent:** {result.answer}"]
    if result.leads:
        lines += ["", f"**Not looked into:** {', '.join(result.leads)}"]
    return lines


def _render_step(step: "ToolResult") -> list[str]:
    lines = ["", f"### {step.tool} `{json.dumps(step.params)}`", ""]
    if step.results:
        lines += ["| Name | Type | Value |", "| --- | --- | --- |"]
        lines += [
            f"| {_cell(item.name)} | {_cell(item.type)} | {_cell(item.value)} |"
            for item in step.results
        ]
    if step.error:
        lines += ["", f"**Failed:** {step.error}"]
    if not step.results and not step.error:
        lines.append("Nothing found.")

    return lines


def _cell(text: str) -> str:
    """One line that cannot break the table."""
    return " ".join(text.split()).replace("|", "\\|")
