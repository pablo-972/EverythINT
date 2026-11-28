import typer

from cli.config_commands import config_app
from cli.options import CliState, ConfigOption, LogLevelOption
from cli.scan_command import scan
from core.exceptions import EverythINTError


app = typer.Typer(
    name="evint",
    help="EvINT (EverythINT): AI-driven all-source intelligence.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)
app.add_typer(config_app, name="config")
app.command("scan")(scan)


@app.callback()
def root(
    ctx: typer.Context,
    config: ConfigOption = None,
    log_level: LogLevelOption = None,
) -> None:
    """EvINT (EverythINT): AI-driven all-source intelligence."""
    ctx.obj = CliState.from_options(config=config, log_level=log_level)


def run() -> None:
    """Console script entry point: run the CLI, print project errors."""
    try:
        app()
    except EverythINTError as exc:
        typer.echo(f"error: {exc}", err=True)
        raise SystemExit(1) from None
