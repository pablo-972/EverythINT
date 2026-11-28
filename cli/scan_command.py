from typing import Annotated

import typer

from cli.options import load_cli_settings
from core.config.sources import SettingsValues
from core.utils.logger import get_logger, setup_logging


logger = get_logger(__name__)


def scan(
    ctx: typer.Context,
    target: Annotated[
        str,
        typer.Argument(help="Seed of the investigation: a domain or email."),
    ],
    purpose: Annotated[
        str,
        typer.Option(help="Why this investigation is run."),
    ],
    legal_basis: Annotated[
        str,
        typer.Option(help="Legal basis that allows it."),
    ],
    max_depth: Annotated[
        int | None,
        typer.Option(min=0, help="Override agent.max_depth."),
    ] = None,
    max_tool_calls: Annotated[
        int | None,
        typer.Option(min=1, help="Override budget.max_tool_calls."),
    ] = None,
    tor: Annotated[
        bool | None,
        typer.Option("--tor/--no-tor", help="Override network.tor.enabled."),
    ] = None,
) -> None:
    """Run an investigation from a seed entity."""
    settings = load_cli_settings(
        ctx,
        _build_overrides(
            max_depth=max_depth,
            max_tool_calls=max_tool_calls,
            tor=tor,
        ),
    )
    setup_logging(level=settings.log.level, log_dir=settings.paths.log_dir)
    logger.info("scan requested for %s (purpose: %s)", target, purpose)

    typer.echo("error: the agent loop is not implemented yet", err=True)
    raise typer.Exit(code=1)


def _build_overrides(
    *,
    max_depth: int | None,
    max_tool_calls: int | None,
    tor: bool | None,
) -> SettingsValues:
    overrides: SettingsValues = {}
    if max_depth is not None:
        overrides["agent"] = {"max_depth": max_depth}
    if max_tool_calls is not None:
        overrides["budget"] = {"max_tool_calls": max_tool_calls}
    if tor is not None:
        overrides["network"] = {"tor": {"enabled": tor}}

    return overrides
