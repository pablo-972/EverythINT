import argparse

from config.sections.log import LogLevel


def add_log_level_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=[level.value for level in LogLevel],
        help="Overrides log.level of evint.toml",
    )
