import csv
import io

from core.report.models import Report


COLUMNS = ("agent", "name", "type", "value")

# A spreadsheet runs a cell that starts with one of these as a formula.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def render(report: Report) -> str:
    """What the agents found, one row per value. The planner and the steps
    are only in the JSON."""
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(COLUMNS)

    for agent_name, agent in report.agents.items():
        for name, types in agent.found.items():
            for type_, values in types.items():
                for value in values:
                    row = (agent_name, name, type_, value)
                    writer.writerow([_protect(cell) for cell in row])

    return text.getvalue()


def _protect(cell: str) -> str:
    """A quote before what a spreadsheet would run, as OWASP advises: what
    the services return is written by others."""
    if cell.startswith(FORMULA_STARTS):
        return f"'{cell}"

    return cell
