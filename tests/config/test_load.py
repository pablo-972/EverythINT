import tomllib
from pathlib import Path
from typing import Any

import pytest

from config.load import load_settings
from config.project import CONFIG_PATHS
from config.settings import Settings
from core.exceptions import ConfigError
from tests.conftest import ConfigWriter


EXAMPLE_PATHS = tuple(
    path.with_suffix(".example.toml") for path in CONFIG_PATHS
)


def flatten_keys(values: dict[str, Any], prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for key, value in values.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            keys |= flatten_keys(value, prefix=f"{path}.")
        elif value is not None:
            keys.add(path)

    return keys


def test_defaults_load_without_config_file() -> None:
    settings = load_settings()

    assert settings.investigation.max_depth == 2
    assert settings.model.provider in settings.providers


def test_config_file_overrides_defaults(write_config: ConfigWriter) -> None:
    write_config("[investigation]\nmax_depth = 5\n")

    settings = load_settings()

    assert settings.investigation.max_depth == 5
    assert settings.investigation.tool_concurrency == 4


def test_every_config_file_is_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    general = tmp_path / "evint.toml"
    general.write_text('[log]\nlevel = "ERROR"\n', encoding="utf-8")
    ai = tmp_path / "ai.toml"
    ai.write_text("[model]\ntemperature = 0.7\n", encoding="utf-8")
    monkeypatch.setitem(Settings.model_config, "toml_file", (general, ai))

    settings = load_settings()

    assert settings.log.level == "ERROR"
    assert settings.model.temperature == 0.7


def test_changing_a_provider_keeps_its_other_defaults(
    write_config: ConfigWriter,
) -> None:
    write_config("[providers.ollama_chat.options]\nnum_ctx = 4096\n")

    provider = load_settings().providers["ollama_chat"]

    assert provider.options == {"num_ctx": 4096, "think": False}
    assert provider.api_base == "http://localhost:11434"


def test_adding_a_provider_keeps_the_built_in_ones(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EVINT_PROVIDERS__OPENAI__API_KEY", "abc")

    assert set(load_settings().providers) == {"ollama_chat", "openai"}


def test_environment_overrides_config_file(
    write_config: ConfigWriter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_config("[investigation]\nmax_depth = 5\n")
    monkeypatch.setenv("EVINT_INVESTIGATION__MAX_DEPTH", "7")

    assert load_settings().investigation.max_depth == 7


def test_cli_overrides_beat_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EVINT_INVESTIGATION__MAX_DEPTH", "7")

    settings = load_settings({"investigation": {"max_depth": 1}})

    assert settings.investigation.max_depth == 1


def test_dotenv_file_sets_secrets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "EVINT_TOOLS__SHODAN__API_KEY=abc\nOTHER_TOOL_VAR=1\n",
        encoding="utf-8",
    )
    monkeypatch.setitem(Settings.model_config, "env_file", env_file)

    api_key = load_settings().tools.shodan.api_key

    assert api_key is not None
    assert api_key.get_secret_value() == "abc"


def test_environment_sets_provider_inside_dict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "EVINT_PROVIDERS__OLLAMA_CHAT__API_BASE",
        "http://ollama:11434",
    )

    provider = load_settings().providers["ollama_chat"]

    assert provider.api_base == "http://ollama:11434"
    assert provider.options["think"] is False


def test_unknown_key_lists_allowed_keys(write_config: ConfigWriter) -> None:
    write_config("[investigation]\nmax_dept = 5\n")

    with pytest.raises(ConfigError) as error:
        load_settings()

    message = str(error.value)
    assert 'unknown key "investigation.max_dept"' in message
    assert "max_depth" in message


def test_unknown_key_inside_provider_lists_allowed_keys(
    write_config: ConfigWriter,
) -> None:
    write_config('[providers.openai]\nkey = "a"\n')

    with pytest.raises(ConfigError, match="api_base"):
        load_settings()


def test_out_of_range_value_names_the_option(
    write_config: ConfigWriter,
) -> None:
    write_config("[investigation]\nrelevance_threshold = 2\n")

    option = r"investigation\.relevance_threshold"
    with pytest.raises(ConfigError, match=option):
        load_settings()


def test_model_name_without_provider_is_rejected(
    write_config: ConfigWriter,
) -> None:
    write_config('[model]\nname = "qwen2.5:3b"\n')

    with pytest.raises(ConfigError, match=r"model\.name"):
        load_settings()


def test_invalid_toml_error_names_the_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    valid = tmp_path / "evint.toml"
    valid.write_text('[log]\nlevel = "ERROR"\n', encoding="utf-8")
    invalid = tmp_path / "tools.toml"
    invalid.write_text("[network\n", encoding="utf-8")
    monkeypatch.setitem(Settings.model_config, "toml_file", (valid, invalid))

    with pytest.raises(ConfigError, match=r"invalid TOML file: .*tools\.toml"):
        load_settings()


def test_example_configs_load_to_the_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    defaults = load_settings()
    monkeypatch.setitem(
        Settings.model_config,
        "toml_file",
        EXAMPLE_PATHS,
    )

    assert load_settings() == defaults


def test_example_configs_document_every_option() -> None:
    example: set[str] = set()
    for path in EXAMPLE_PATHS:
        example |= flatten_keys(tomllib.loads(path.read_text("utf-8")))

    defaults = flatten_keys(load_settings().model_dump())

    assert example == defaults
