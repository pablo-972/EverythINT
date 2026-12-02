import argparse
import sys

from cli.options import load_settings_from_args
from config.load import SettingsValues
from config.project import LOG_PATH
from core.utils.logger import get_logger, setup_logging


logger = get_logger(__name__)


def add_scan_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments of `scan`."""
    parser.add_argument(
        "target",
        help="Seed of the investigation: a domain or an email",
    )
    parser.add_argument(
        "--purpose",
        required=True,
        help="Why this investigation is run",
    )
    parser.add_argument(
        "--legal-basis",
        required=True,
        help="Legal basis that allows it",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        help="Override investigation.max_depth",
    )
    parser.add_argument(
        "--max-tool-calls",
        type=int,
        help="Override budget.max_tool_calls",
    )
    parser.add_argument(
        "--tor",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Override network.tor.enabled",
    )


def scan(args: argparse.Namespace) -> None:
    """`evint scan`: run an investigation from a seed entity."""
    settings = load_settings_from_args(args, _build_scan_overrides(args))
    setup_logging(level=settings.log.level, log_dir=LOG_PATH)
    logger.info(
        "scan requested for %s (purpose: %s)",
        args.target,
        args.purpose,
    )

    sys.exit("error: the agent loop is not implemented yet")


def _build_scan_overrides(args: argparse.Namespace) -> SettingsValues:
    overrides: SettingsValues = {}
    if args.max_depth is not None:
        overrides["investigation"] = {"max_depth": args.max_depth}
    if args.max_tool_calls is not None:
        overrides["budget"] = {"max_tool_calls": args.max_tool_calls}
    if args.tor is not None:
        overrides["network"] = {"tor": {"enabled": args.tor}}

    return overrides
