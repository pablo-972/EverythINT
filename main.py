import io
import sys

from cli.parser import build_parser
from config.exceptions import EverythINTError


EXIT_INTERRUPTED = 130


def main() -> None:
    _use_utf8()
    parser = build_parser()
    args = parser.parse_args()

    try:
        args.run(args)
    except EverythINTError as exc:
        sys.exit(f"error: {exc}")
    except KeyboardInterrupt:
        sys.exit(EXIT_INTERRUPTED)


def _use_utf8() -> None:
    """Windows gives a redirected output an encoding without the marks and
    lines of the report, and printing them would fail."""
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
