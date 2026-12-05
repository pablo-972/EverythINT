import argparse

from cli.commands.agent import add_agent_arguments
from cli.commands.config import add_config_arguments
from cli.options import add_log_level_argument


BANNER = r"""
  _____         ___   _   _   _____
 | ____|__   __|_ _| | \ | | |_   _|
 |  _|  \ \ / / | |  |  \| |   | |
 | |___  \ V /  | |  | |\  |   | |
 |_____|  \_/  |___| |_| \_|   |_|
"""


class _BannerParser(argparse.ArgumentParser):
    """Shows the banner above the help of `evint`."""
    def format_help(self) -> str:
        return f"{BANNER}\n{super().format_help()}"


def build_parser() -> argparse.ArgumentParser:
    parser = _BannerParser(
        prog="evint",
        description="EvINT (EverythINT): AI-driven all-source intelligence.",
    )

    add_log_level_argument(parser)
    _add_commands(parser)

    return parser





def _add_commands(parser: argparse.ArgumentParser) -> None:
    # The commands get a plain parser: the banner is only for `evint --help`.
    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        parser_class=argparse.ArgumentParser,
    )

    config = subparsers.add_parser("config", help="Inspect the effective configuration")
    agent = subparsers.add_parser("agent", help="Run one agent")

    add_config_arguments(config)
    add_agent_arguments(agent)
