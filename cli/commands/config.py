import argparse
import json

from config.load import load_settings


def add_config_arguments(parser: argparse.ArgumentParser) -> None:
    subparsers = parser.add_subparsers(dest="action", required=True)

    show = subparsers.add_parser(
        "show",
        help="Print the effective configuration as JSON",
    )
    check = subparsers.add_parser(
        "check",
        help="Validate the configuration",
    )

    show.set_defaults(run=show_config)
    check.set_defaults(run=check_config)


def show_config(args: argparse.Namespace) -> None:
    settings = load_settings()

    print(json.dumps(settings.model_dump(mode="json"), indent=2))


def check_config(args: argparse.Namespace) -> None:
    load_settings()

    print("configuration is valid")
