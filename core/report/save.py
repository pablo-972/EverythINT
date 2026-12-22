from collections.abc import Callable
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from core.exceptions import ReportError
from core.report.formats import csv, json, stix
from core.report.models import Report


class ReportFormat(StrEnum):
    JSON = "json"
    CSV = "csv"
    STIX = "stix"


Renderer = Callable[[Report], str]

# How each format is written, and the extension of its file.
FORMATS: dict[ReportFormat, tuple[Renderer, str]] = {
    ReportFormat.JSON: (json.render, "json"),
    ReportFormat.CSV: (csv.render, "csv"),
    # STIX is JSON, apart from the JSON of EvINT.
    ReportFormat.STIX: (stix.render, "stix.json"),
}


def save_report(
    report: Report,
    report_format: ReportFormat,
    folder: Path,
) -> Path:
    """Write the report to a new file of the folder, named by its time, and
    return its path."""
    render, extension = FORMATS[report_format]
    text = render(report)
    time = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    path = folder / f"search-{time}.{extension}"
    temporary = path.with_suffix(".tmp")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # Written whole or not at all.
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    except OSError as exc:
        raise ReportError(f"cannot save the report: {exc}") from exc

    return path
