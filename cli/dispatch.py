import argparse
from collections.abc import Callable

from cli.commands.config import check_config, show_config
from cli.commands.scan import scan
from cli.commands.tool import tool


CommandHandler = Callable[[argparse.Namespace], None]

COMMANDS: dict[str, CommandHandler] = {
    "config show": show_config,
    "config check": check_config,
    "scan": scan,
    "tool": tool,
}


def run_command(args: argparse.Namespace) -> None:
    """Run the command that the parsed arguments name."""
    handler = COMMANDS[_get_command_name(args)]
    handler(args)


def _get_command_name(args: argparse.Namespace) -> str:
    if args.command == "config":
        return f"config {args.config_command}"

    return str(args.command)
