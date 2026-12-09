import argparse
import asyncio
from pathlib import Path

from config.load import load_settings
from config.sections.path import LOG_PATH, REPORTS_PATH
from core.orchestrator import run_search
from core.report.formats import console
from core.report.models import Report
from core.report.save import ReportFormat, save_report
from core.utils.logger import setup_logging


def add_search_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "request",
        help="What to find, in your own words",
    )
    parser.add_argument(
        "-f",
        "--format",
        type=ReportFormat,
        choices=list(ReportFormat),
        help="Also save the result in this format",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=REPORTS_PATH,
        help="Folder of the saved results (default: reports/)",
    )

    parser.set_defaults(run=run_search_command)


def run_search_command(args: argparse.Namespace) -> None:
    settings = load_settings()
    
    log_level = args.log_level
    if log_level is None:
        log_level = settings.log.level
    setup_logging(level=log_level, log_dir=LOG_PATH)

    search = asyncio.run(run_search(args.request, settings))
    report = Report.from_search(search)

    print()
    print(console.render(report))

    if args.format:
        path = save_report(report, args.format, args.output)
        print(f"saved: {path}")
