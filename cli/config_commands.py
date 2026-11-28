import json

import typer

from cli.options import get_state, load_cli_settings
from core.config.check import ToolState, check_tools


config_app = typer.Typer(
    help="Inspect the effective configuration.",
    no_args_is_help=True,
)


@config_app.command("show")
def show_config(ctx: typer.Context) -> None:
    """Print the effective configuration as JSON, secrets masked."""
    settings = load_cli_settings(ctx)
    typer.echo(f"config file: {_describe_config_file(ctx)}", err=True)
    typer.echo(json.dumps(settings.model_dump(mode="json"), indent=2))


@config_app.command("check")
def check_config(ctx: typer.Context) -> None:
    """Validate the configuration and report which tools are usable."""
    settings = load_cli_settings(ctx)
    typer.echo(f"configuration is valid ({_describe_config_file(ctx)})")
    typer.echo("")
    typer.echo("tools:")

    statuses = check_tools(settings)
    width = max(len(status.name) for status in statuses)
    for status in statuses:
        line = f"  {status.name:<{width}}  {status.state.value}"
        if status.hint:
            line += f" ({status.hint})"
        typer.echo(line)

    disabled = [s for s in statuses if s.state is not ToolState.READY]
    if disabled:
        typer.echo("")
        typer.echo(f"{len(disabled)} of {len(statuses)} tools disabled")


def _describe_config_file(ctx: typer.Context) -> str:
    config_file = get_state(ctx).config_file
    if config_file is None:
        return "none, defaults and environment only"

    return str(config_file)
