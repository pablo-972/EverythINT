import os
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from config.settings import ENV_PREFIX
from core.settings.schema.root import Settings


ConfigWriter = Callable[[str], Path]


@pytest.fixture(autouse=True)
def isolated_config(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[None]:
    """Keep the developer's EVINT_* variables, .env and evint.toml out of
    the tests."""
    for name in list(os.environ):
        if name.startswith(ENV_PREFIX):
            monkeypatch.delenv(name)

    monkeypatch.setitem(
        Settings.model_config,
        "toml_file",
        tmp_path / "missing.toml",
    )
    monkeypatch.setitem(Settings.model_config, "env_file", None)

    yield


@pytest.fixture
def write_config(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> ConfigWriter:
    """Write the evint.toml the settings will read."""

    def write(text: str) -> Path:
        path = tmp_path / "evint.toml"
        path.write_text(text, encoding="utf-8")
        monkeypatch.setitem(Settings.model_config, "toml_file", path)
        return path

    return write
