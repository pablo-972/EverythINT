import tomllib
from pathlib import Path
from typing import Any

import pytest

from config.paths import EXAMPLE_CONFIG_PATH, ROOT_PATH
from core.exceptions import ConfigError
from core.settings.schema.root import Settings
from core.settings.sources import load_settings
from tests.conftest import ConfigWriter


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

    assert settings.agent.max_depth == 2
    assert settings.providers["ollama"].base_url.host == "localhost"
    assert settings.paths.prompts_dir is None


def test_config_file_overrides_defaults(write_config: ConfigWriter) -> None:
    write_config("[agent]\nmax_depth = 5\n")

    settings = load_settings()

    assert settings.agent.max_depth == 5
    assert settings.agent.tool_concurrency == 4


def test_partial_model_role_keeps_default_model(
    write_config: ConfigWriter,
) -> None:
    write_config("[models.report]\ntemperature = 0.7\n")

    settings = load_settings()

    assert settings.models.report.temperature == 0.7
    assert settings.models.report.model == "qwen3:8b"


def test_environment_overrides_config_file(
    write_config: ConfigWriter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_config("[agent]\nmax_depth = 5\n")
    monkeypatch.setenv("EVINT_AGENT__MAX_DEPTH", "7")

    assert load_settings().agent.max_depth == 7


def test_cli_overrides_beat_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EVINT_AGENT__MAX_DEPTH", "7")

    settings = load_settings({"agent": {"max_depth": 1}})

    assert settings.agent.max_depth == 1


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
        "EVINT_PROVIDERS__OLLAMA__BASE_URL",
        "http://ollama:11434/v1",
    )

    settings = load_settings()

    assert settings.providers["ollama"].base_url.host == "ollama"


def test_relative_prompts_dir_starts_at_project_root(
    write_config: ConfigWriter,
) -> None:
    write_config('[paths]\nprompts_dir = "prompts"\n')

    assert load_settings().paths.prompts_dir == ROOT_PATH / "prompts"


def test_unknown_key_lists_allowed_keys(write_config: ConfigWriter) -> None:
    write_config("[agent]\nmax_dept = 5\n")

    with pytest.raises(ConfigError) as error:
        load_settings()

    message = str(error.value)
    assert 'unknown key "agent.max_dept"' in message
    assert "max_depth" in message


def test_unknown_key_inside_provider_lists_allowed_keys(
    write_config: ConfigWriter,
) -> None:
    write_config('[providers.ollama]\nbase_url = "http://x/v1"\nkey = "a"\n')

    with pytest.raises(ConfigError, match="base_url"):
        load_settings()


def test_out_of_range_value_names_the_option(
    write_config: ConfigWriter,
) -> None:
    write_config("[agent]\nrelevance_threshold = 2\n")

    with pytest.raises(ConfigError, match=r"agent\.relevance_threshold"):
        load_settings()


def test_model_role_with_unknown_provider_is_rejected(
    write_config: ConfigWriter,
) -> None:
    write_config('[models.intake]\nprovider = "vllm"\n')

    with pytest.raises(ConfigError, match='unknown provider "vllm"'):
        load_settings()


def test_invalid_toml_raises_config_error(write_config: ConfigWriter) -> None:
    write_config("[agent\n")

    with pytest.raises(ConfigError, match="invalid TOML"):
        load_settings()


def test_example_config_loads_to_the_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    defaults = load_settings()
    monkeypatch.setitem(Settings.model_config, "toml_file", EXAMPLE_CONFIG_PATH)

    assert load_settings() == defaults


def test_example_config_documents_every_option() -> None:
    with EXAMPLE_CONFIG_PATH.open("rb") as file:
        example = flatten_keys(tomllib.load(file))
    defaults = flatten_keys(load_settings().model_dump())

    assert example == defaults
