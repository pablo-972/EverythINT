import argparse

from cli.commands.config import add_config_arguments
from cli.commands.models import add_models_arguments
from cli.commands.search import add_search_arguments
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
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    add_log_level_argument(parser)
    _add_commands(parser)

    return parser


def _add_commands(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="command", required=True)

    config = subparsers.add_parser(
        "config",
        help="Inspect the effective configuration",
    )
    models = subparsers.add_parser(
        "models",
        help="Pull or remove the models of Ollama",
    )
    search = subparsers.add_parser(
        "search",
        help="Plan a search and run its agents",
    )

    add_config_arguments(config)
    add_models_arguments(models)
    add_search_arguments(search)
