import argparse


LOG_LEVELS = (
    "DEBUG", 
    "INFO", 
    "WARNING", 
    "ERROR",
)


def add_log_level_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--log-level",
        type=str.upper,
        choices=LOG_LEVELS,
        help="Overrides log.level of evint.toml",
    )
