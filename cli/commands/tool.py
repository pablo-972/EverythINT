import argparse
import asyncio
from collections.abc import Sequence
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from cli.options import load_settings_from_args
from config.project import LOG_PATH
from core.tools.run import TOOLS, run_tool
from core.utils.logger import setup_logging


def add_tool_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments of `tool`."""
    parser.add_argument(
        "name",
        choices=sorted(TOOLS),
        help="Tool to run",
    )
    parser.add_argument(
        "query",
        help="What to look for, such as a domain",
    )


def tool(args: argparse.Namespace) -> None:
    """`evint tool`: run one tool, without any model."""
    settings = load_settings_from_args(args)
    setup_logging(level=settings.log.level, log_dir=LOG_PATH)

    results = asyncio.run(run_tool(args.name, args.query, settings))

    _print_table(results)
    print(f"{len(results)} results")


def _print_table(results: Sequence[BaseModel]) -> None:
    if not results:
        return

    rows = [list(type(results[0]).model_fields)]
    for result in results:
        rows.append([_format_value(value) for _, value in result])

    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    for row in rows:
        cells = zip(row, widths, strict=True)
        print("  ".join(f"{cell:<{width}}" for cell, width in cells).rstrip())

    print()


def _format_value(value: Any) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()

    return str(value)
