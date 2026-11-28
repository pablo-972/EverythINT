from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

import typer

from core.config.settings.root import Settings
from core.config.sources import (
    SettingsValues,
    load_settings,
    merge_values,
    resolve_config_file,
)


# Options shared by every command
ConfigOption = Annotated[
    Path | None,
    typer.Option(
        "--config",
        "-c",
        envvar="EVINT_CONFIG",
        help="Config file (TOML). Default: evint.toml at the project root.",
        dir_okay=False,
    ),
]
LogLevelOption = Annotated[
    str | None,
    typer.Option(
        "--log-level",
        help="DEBUG, INFO, WARNING or ERROR.",
        case_sensitive=False,
    ),
]


@dataclass(frozen=True)
class CliState:
    """What the root command parsed, handed to the subcommands."""

    config_file: Path | None
    overrides: SettingsValues = field(default_factory=dict)

    @classmethod
    def from_options(
        cls,
        *,
        config: Path | None,
        log_level: str | None,
    ) -> "CliState":
        overrides = {}
        if log_level is not None:
            overrides["log"] = {"level": log_level.upper()}

        return cls(
            config_file=resolve_config_file(config),
            overrides=overrides,
        )


def get_state(ctx: typer.Context) -> CliState:
    state = ctx.find_root().obj
    if not isinstance(state, CliState):
        return CliState(config_file=resolve_config_file(None))

    return state


def load_cli_settings(
    ctx: typer.Context,
    overrides: SettingsValues | None = None,
) -> Settings:
    """Load the settings with the root options and command flags applied."""
    state = get_state(ctx)
    return load_settings(
        config_file=state.config_file,
        overrides=merge_values(state.overrides, overrides or {}),
    )
