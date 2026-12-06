from collections.abc import Callable
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from core.report.formats import csv, json, stix
from core.report.models import Report


class ReportFormat(StrEnum):
    JSON = "json"
    CSV = "csv"
    STIX = "stix"


RENDERERS: dict[ReportFormat, Callable[[Report], str]] = {
    ReportFormat.JSON: json.render,
    ReportFormat.CSV: csv.render,
    ReportFormat.STIX: stix.render,
}

# STIX is JSON, apart from the JSON of EvINT.
EXTENSIONS: dict[ReportFormat, str] = {
    ReportFormat.JSON: "json",
    ReportFormat.CSV: "csv",
    ReportFormat.STIX: "stix.json",
}


def save_report(
    report: Report,
    report_format: ReportFormat,
    folder: Path,
) -> Path:
    """Write the report to a new file of the folder, named by its time, and
    return its path."""
    text = RENDERERS[report_format](report)
    time = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    path = folder / f"search-{time}.{EXTENSIONS[report_format]}"
    folder.mkdir(parents=True, exist_ok=True)

    # Written whole or not at all.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)
    return path
