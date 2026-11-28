from pathlib import Path
from typing import Any

import pytest

from core.config.paths import EXAMPLE_CONFIG_PATH, ROOT_PATH
from core.config.settings.root import Settings
from core.config.sources import (
    load_settings,
    merge_values,
    parse_config_text,
    read_config_file,
)
from core.exceptions import ConfigError


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "evint.toml"
    path.write_text(text, encoding="utf-8")
    return path


def load(config_file: Path | None = None, **kwargs: Any) -> Settings:
    return load_settings(config_file=config_file, env_file=None, **kwargs)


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
    settings = load()

    assert settings.agent.max_depth == 2
    assert settings.providers["ollama"].base_url.host == "localhost"
    assert settings.paths.work_dir == ROOT_PATH / ".evint"


def test_config_file_overrides_defaults(tmp_path: Path) -> None:
    config = write_config(tmp_path, "[agent]\nmax_depth = 5\n")

    settings = load(config)

    assert settings.agent.max_depth == 5
    assert settings.agent.tool_concurrency == 4


def test_partial_model_role_keeps_default_model(tmp_path: Path) -> None:
    config = write_config(tmp_path, "[models.report]\ntemperature = 0.7\n")

    settings = load(config)

    assert settings.models.report.temperature == 0.7
    assert settings.models.report.model == "qwen3:8b"


def test_environment_overrides_config_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config = write_config(tmp_path, "[agent]\nmax_depth = 5\n")
    monkeypatch.setenv("EVINT_AGENT__MAX_DEPTH", "7")

    assert load(config).agent.max_depth == 7


def test_cli_overrides_beat_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("EVINT_AGENT__MAX_DEPTH", "7")

    settings = load(overrides={"agent": {"max_depth": 1}})

    assert settings.agent.max_depth == 1


def test_dotenv_file_sets_secrets(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "EVINT_TOOLS__SHODAN__API_KEY=abc\nOTHER_TOOL_VAR=1\n",
        encoding="utf-8",
    )

    settings = load_settings(env_file=env_file)

    api_key = settings.tools.shodan.api_key
    assert api_key is not None
    assert api_key.get_secret_value() == "abc"


def test_environment_sets_provider_inside_dict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "EVINT_PROVIDERS__OLLAMA__BASE_URL",
        "http://ollama:11434/v1",
    )

    settings = load()

    assert settings.providers["ollama"].base_url.host == "ollama"


def test_relative_work_dir_starts_at_project_root(tmp_path: Path) -> None:
    config = write_config(tmp_path, '[paths]\nwork_dir = "state"\n')

    assert load(config).paths.work_dir == ROOT_PATH / "state"


def test_unknown_key_lists_allowed_keys(tmp_path: Path) -> None:
    config = write_config(tmp_path, "[agent]\nmax_dept = 5\n")

    with pytest.raises(ConfigError) as error:
        load(config)

    message = str(error.value)
    assert 'unknown key "agent.max_dept"' in message
    assert "max_depth" in message


def test_unknown_key_inside_provider_lists_allowed_keys(
    tmp_path: Path,
) -> None:
    config = write_config(
        tmp_path,
        '[providers.ollama]\nbase_url = "http://x/v1"\nkey = "a"\n',
    )

    with pytest.raises(ConfigError, match="base_url"):
        load(config)


def test_out_of_range_value_names_the_option(tmp_path: Path) -> None:
    config = write_config(tmp_path, "[agent]\nrelevance_threshold = 2\n")

    with pytest.raises(ConfigError, match=r"agent\.relevance_threshold"):
        load(config)


def test_model_role_with_unknown_provider_is_rejected(
    tmp_path: Path,
) -> None:
    config = write_config(tmp_path, '[models.intake]\nprovider = "vllm"\n')

    with pytest.raises(ConfigError, match='unknown provider "vllm"'):
        load(config)


def test_invalid_toml_raises_config_error() -> None:
    with pytest.raises(ConfigError, match="invalid TOML"):
        parse_config_text("[agent\n", source=Path("evint.toml"))


def test_missing_config_file_raises_config_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="config file not found"):
        read_config_file(tmp_path / "missing.toml")


def test_merge_values_merges_nested_dictionaries() -> None:
    merged = merge_values(
        {"agent": {"max_depth": 1, "param_retries": 2}, "log": {}},
        {"agent": {"max_depth": 3}},
    )

    assert merged == {"agent": {"max_depth": 3, "param_retries": 2}, "log": {}}


def test_example_config_loads_to_the_defaults() -> None:
    assert load(EXAMPLE_CONFIG_PATH) == load()


def test_example_config_documents_every_option() -> None:
    example = flatten_keys(read_config_file(EXAMPLE_CONFIG_PATH))
    defaults = flatten_keys(load().model_dump())

    assert example == defaults
