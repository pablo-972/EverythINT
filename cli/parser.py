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
DESCRIPTION = "EvINT (EverythINT): AI-driven all-source intelligence."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evint",
        description=f"{BANNER}\n{DESCRIPTION}",
        # Keeps the lines of the banner.
        formatter_class=argparse.RawDescriptionHelpFormatter, 
    )

    add_log_level_argument(parser)
    _add_commands(parser)

    return parser


def _add_commands(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="command", required=True)

    config = subparsers.add_parser("config", help="Inspect the effective configuration")
    agent = subparsers.add_parser("agent", help="Run one agent")

    add_config_arguments(config)
    add_agent_arguments(agent)
