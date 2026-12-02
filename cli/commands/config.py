import argparse
import json
import sys

from cli.options import describe_config_files, load_settings_from_args
from core.tools.check import ToolState, ToolStatus, check_tools


def show_config(args: argparse.Namespace) -> None:
    """`evint config show`: the effective config as JSON, secrets masked."""
    settings = load_settings_from_args(args)

    print(f"config files: {describe_config_files()}", file=sys.stderr)
    print(json.dumps(settings.model_dump(mode="json"), indent=2))


def check_config(args: argparse.Namespace) -> None:
    """`evint config check`: validate the config, list the usable tools."""
    settings = load_settings_from_args(args)
    statuses = check_tools(settings)

    print(f"configuration is valid ({describe_config_files()})")
    print()
    print("tools:")
    _print_tool_statuses(statuses)


def _print_tool_statuses(statuses: list[ToolStatus]) -> None:
    width = max(len(status.name) for status in statuses)
    for status in statuses:
        line = f"  {status.name:<{width}}  {status.state.value}"
        if status.hint:
            line += f" ({status.hint})"
        print(line)

    disabled = [s for s in statuses if s.state is not ToolState.READY]
    if disabled:
        print()
        print(f"{len(disabled)} of {len(statuses)} tools disabled")
