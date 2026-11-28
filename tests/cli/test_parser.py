import pytest

from cli.parser import BANNER, build_parser


def test_help_starts_with_the_banner() -> None:
    assert build_parser().format_help().startswith(BANNER)


def test_command_help_has_no_banner(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["scan", "--help"])

    assert BANNER not in capsys.readouterr().out


def test_common_options_go_before_the_command() -> None:
    args = build_parser().parse_args(["--log-level", "debug", "config", "show"])

    assert args.log_level == "debug"
    assert args.command == "config"
    assert args.config_command == "show"


def test_there_is_no_config_file_option() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["-c", "my.toml", "config", "show"])


def test_config_needs_a_subcommand() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["config"])


def test_scan_requires_purpose_and_legal_basis(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["scan", "example.com"])

    assert "--purpose" in capsys.readouterr().err


def test_scan_overrides_are_unset_by_default() -> None:
    args = build_parser().parse_args(
        ["scan", "example.com", "--purpose", "p", "--legal-basis", "l"],
    )

    assert args.max_depth is None
    assert args.max_tool_calls is None
    assert args.tor is None


def test_no_tor_sets_tor_to_false() -> None:
    args = build_parser().parse_args(
        [
            "scan",
            "example.com",
            "--purpose",
            "p",
            "--legal-basis",
            "l",
            "--no-tor",
        ],
    )

    assert args.tor is False
