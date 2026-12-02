import argparse

from cli.commands.scan import add_scan_arguments
from cli.commands.tool import add_tool_arguments
from cli.options import add_common_arguments


BANNER = r"""
  _____         ___   _   _   _____
 | ____|__   __|_ _| | \ | | |_   _|
 |  _|  \ \ / / | |  |  \| |   | |
 | |___  \ V /  | |  | |\  |   | |
 |_____|  \_/  |___| |_| \_|   |_|
"""


def build_parser() -> argparse.ArgumentParser:
    parser = _BannerParser(
        prog="evint",
        description="EvINT (EverythINT): AI-driven all-source intelligence.",
    )

    add_common_arguments(parser)
    _add_commands(parser)

    return parser


class _BannerParser(argparse.ArgumentParser):
    """Shows the banner above the help of `evint`."""
    def format_help(self) -> str:
        return f"{BANNER}\n{super().format_help()}"


def _add_commands(parser: argparse.ArgumentParser) -> None:
    # The commands get a plain parser: the banner is only for `evint --help`.
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        parser_class=argparse.ArgumentParser,
    )

    config = subparsers.add_parser("config", help="Inspect the effective configuration")
    scan = subparsers.add_parser("scan", help="Run an investigation from a seed entity")
    tool = subparsers.add_parser("tool", help="Run one tool, without any model")

    _add_config_commands(config)
    add_scan_arguments(scan)
    add_tool_arguments(tool)


def _add_config_commands(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="config_command", required=True)

    subparsers.add_parser("show", help="Print the effective configuration as JSON, secrets masked")
    subparsers.add_parser("check", help="Validate the configuration and list the usable tools")
