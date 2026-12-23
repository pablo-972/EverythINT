from rich.console import Console
from rich.logging import RichHandler

from cli.console.report import MAX_WIDTH


def build_log_handler() -> RichHandler:
    """The logs on stderr, with colors and long lines wrapped. The file
    keeps the plain format, with the module of each line."""
    console = Console(stderr=True)
    console.width = min(console.width, MAX_WIDTH)
    return RichHandler(
        console=console,
        show_path=False,
        log_time_format="%H:%M:%S",
    )
