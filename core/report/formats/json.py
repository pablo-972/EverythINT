from core.report.models import Report


def render(report: Report) -> str:
    return report.model_dump_json(indent=2) + "\n"
