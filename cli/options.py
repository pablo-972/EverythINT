import argparse

from config.paths import CONFIG_PATH
from core.settings.schema.root import Settings
from core.settings.sources import SettingsValues, load_settings


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    """Arguments shared by every command."""
    parser.add_argument(
        "--log-level",
        help="DEBUG, INFO, WARNING or ERROR (default: from the config)",
    )


def load_settings_from_args(
    args: argparse.Namespace,
    overrides: SettingsValues | None = None,
) -> Settings:
    """Settings with the common options and the command flags applied."""
    values = dict(overrides or {})
    if args.log_level is not None:
        values["log"] = {"level": args.log_level.upper()}

    return load_settings(values)


def describe_config_file() -> str:
    """The config file in use, for the user."""
    if not CONFIG_PATH.is_file():
        return "none, defaults and environment only"

    return str(CONFIG_PATH)
