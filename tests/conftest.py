import os
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any

import httpx2
import pytest

from config.sections.tools import NetworkSettings
from config.settings import ENV_PREFIX
from core.db.database import Sessions, open_db
from core.tools.gateways.network import Network
from tests.support.fakes import FakeModel


NetworkFactory = Callable[[Callable[..., Any]], Network]


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """The settings of whoever runs the tests do not change them."""
    for name in os.environ:
        if name.upper().startswith(ENV_PREFIX):
            monkeypatch.delenv(name)


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    fake = FakeModel()
    monkeypatch.setattr("core.ai.chat.litellm.acompletion", fake.complete)
    return fake


@pytest.fixture
async def sessions(tmp_path: Path) -> AsyncIterator[Sessions]:
    async with open_db(tmp_path / "db" / "test.db") as opened:
        yield opened


@pytest.fixture
async def make_network(
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[NetworkFactory]:
    """A Network whose requests are answered by a function."""
    real_client = httpx2.AsyncClient
    opened: list[Network] = []

    def make(handler: Callable[..., Any]) -> Network:
        def make_client(**options: Any) -> httpx2.AsyncClient:
            transport = httpx2.MockTransport(handler)
            return real_client(transport=transport, **options)

        with monkeypatch.context() as patch:
            patch.setattr(
                "core.tools.gateways.network.httpx2.AsyncClient",
                make_client,
            )
            network = Network(NetworkSettings(user_agent="test/1"))
        opened.append(network)
        return network

    yield make
    for network in opened:
        await network.client.aclose()
