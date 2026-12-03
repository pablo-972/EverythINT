import argparse
from collections.abc import Callable

from cli.commands.agent import agent
from cli.commands.config import check_config, show_config


CommandHandler = Callable[[argparse.Namespace], None]

COMMANDS: dict[str, CommandHandler] = {
    "config show": show_config,
    "config check": check_config,
    "agent": agent,
}


def run_command(args: argparse.Namespace) -> None:
    handler = COMMANDS[_get_command_name(args)]
    handler(args)


def _get_command_name(args: argparse.Namespace) -> str:
    if args.command == "config":
        return f"config {args.config_command}"

    return str(args.command)
