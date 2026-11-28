import argparse


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments shared by every command."""
    parser.add_argument(
        "--log-level",
        help="DEBUG, INFO, WARNING or ERROR (default: from the config)",
    )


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
        help="Override agent.max_depth",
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
