import argparse
import json
import sys

from cli.options import describe_config_files, load_settings_from_args


def show_config(args: argparse.Namespace) -> None:
    settings = load_settings_from_args(args)

    print(f"config files: {describe_config_files()}", file=sys.stderr)
    print(json.dumps(settings.model_dump(mode="json"), indent=2))


def check_config(args: argparse.Namespace) -> None:
    load_settings_from_args(args)

    print(f"configuration is valid ({describe_config_files()})")
