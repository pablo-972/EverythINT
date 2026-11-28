import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from core.config import sources
from core.config.settings.root import ENV_PREFIX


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

    monkeypatch.setattr(
        sources,
        "DEFAULT_CONFIG_PATH",
        tmp_path / "no-default.toml",
    )
    defaults = sources.load_settings.__kwdefaults__
    assert defaults is not None
    monkeypatch.setitem(defaults, "env_file", None)

    yield
