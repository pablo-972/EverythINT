import argparse
import json
import sys

from config.load import load_settings
from config.sections.path import CONFIG_PATHS


def add_config_arguments(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="action", required=True)

    show = subparsers.add_parser("show", help="Print the effective configuration as JSON")
    check = subparsers.add_parser("check", help="Validate the configuration")

    show.set_defaults(run=show_config)
    check.set_defaults(run=check_config)


def show_config(args: argparse.Namespace) -> None:
    settings = load_settings()

    print(f"config files: {_describe_config_files()}", file=sys.stderr)
    print(json.dumps(settings.model_dump(mode="json"), indent=2))


def check_config(args: argparse.Namespace) -> None:
    load_settings()
    
    print(f"configuration is valid ({_describe_config_files()})")


def _describe_config_files() -> str:
    files = []
    for path in CONFIG_PATHS:
        if path.is_file():
            files.append(path.name)

    if not files:
        return "none, defaults and environment only"
    return ", ".join(files)
