import argparse

from config.load import SettingsValues, load_settings
from config.project import CONFIG_PATHS
from config.settings import Settings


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


def describe_config_files() -> str:
    """The config files in use, for the user."""
    files = [path.name for path in CONFIG_PATHS if path.is_file()]
    return ", ".join(files) or "none, defaults and environment only"
