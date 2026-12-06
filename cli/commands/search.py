import argparse
import asyncio
import json
from pathlib import Path

from config.sections.path import REPORTS_PATH
from core.orchestrator import run_search
from core.report import ReportFormat, save_report
from core.tools.base.result import ToolResult


def add_search_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("request", help="What to find, in your own words")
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
    search = asyncio.run(run_search(args.request, args.log_level))

    for task_result in search.tasks:
        task = task_result.task
        result = task_result.result

        _print_task(task.agent, task.target, task.objective)
        if result.error:
            print(f"stopped: {result.error}")

        _print_steps(result.steps)
        _print_answer(result.answer, result.leads)

    _print_evaluation(search.evaluation.answer, search.evaluation.missing)

    print()
    print(f"{search.tokens} tokens")

    if args.format:
        path = save_report(search, args.format, args.output)
        print(f"saved: {path}")


def _print_task(agent: str, target: str, objective: str) -> None:
    print()
    print(f"== {agent} {target}: {objective}")


def _print_steps(steps: list[ToolResult]) -> None:
    for step in steps:
        print()
        print(f"{step.tool} {json.dumps(step.params)}")

        for item in step.results:
            print(f"  {item.name}  {item.type}  {item.value}")
        if step.error:
            print(f"  failed: {step.error}")


def _print_answer(answer: str, leads: list[str]) -> None:
    print()
    print(answer)

    if leads:
        print(f"(not looked into: {', '.join(leads)})")


def _print_evaluation(answer: str, missing: str) -> None:
    print()
    print("== answer")
    print(answer)

    if missing:
        print(f"(missing: {missing})")
