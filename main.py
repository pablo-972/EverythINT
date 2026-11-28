import sys

from cli.dispatch import run_command
from cli.parser import build_parser
from config.settings import EXIT_INTERRUPTED
from core.exceptions import EverythINTError


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        run_command(args)
    except EverythINTError as exc:
        sys.exit(f"error: {exc}")
    except KeyboardInterrupt:
        sys.exit(EXIT_INTERRUPTED)


if __name__ == "__main__":
    main()
