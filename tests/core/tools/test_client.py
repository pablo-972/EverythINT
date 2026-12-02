import asyncio

import httpx
import pytest

from config.sections.tools import NetworkSettings, TorSettings
from core.exceptions import ToolError
from core.tools import client as client_module
from core.tools.client import build_client, fetch
from tests.fake_web import FakeWeb


URL = "https://service.test/"


@pytest.fixture(autouse=True)
def no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module, "HTTP_RETRY_DELAY", 0)


async def fetch_fake(web: FakeWeb, *, retries: int = 2) -> httpx.Response:
    async with web.client() as client:
        return await fetch(
            client,
            URL,
            params={"q": "a"},
            timeout_seconds=30.0,
            retries=retries,
        )


@pytest.mark.parametrize(
    "failure",
    [
        httpx.Response(429),
        httpx.Response(502),
        httpx.ConnectError("refused"),
        httpx.ReadTimeout(""),
    ],
    ids=["too many requests", "bad gateway", "no connection", "timeout"],
)
async def test_temporary_failures_are_retried(
    failure: httpx.Response | Exception,
) -> None:
    web = FakeWeb(failure, httpx.Response(200, text="ok"))

    response = await fetch_fake(web)

    assert response.text == "ok"
    assert len(web.requests) == 2


async def test_other_failures_are_not_retried() -> None:
    web = FakeWeb(httpx.Response(403), httpx.Response(200))

    with pytest.raises(ToolError, match="HTTP 403"):
        await fetch_fake(web)

    assert len(web.requests) == 1


async def test_each_wait_is_double_the_one_before(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    waits = []

    async def keep_wait(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(client_module, "HTTP_RETRY_DELAY", 2.0)
    monkeypatch.setattr(asyncio, "sleep", keep_wait)
    web = FakeWeb(*[httpx.Response(502) for _ in range(4)])

    with pytest.raises(ToolError, match="HTTP 502"):
        await fetch_fake(web, retries=3)

    assert waits == [2.0, 4.0, 8.0]


async def test_service_that_never_answers_is_an_error() -> None:
    web = FakeWeb(*[httpx.ReadTimeout("") for _ in range(3)])

    with pytest.raises(ToolError, match="no answer in 30 seconds"):
        await fetch_fake(web, retries=2)

    assert len(web.requests) == 3


async def test_timeout_covers_the_whole_request() -> None:
    async def answer_late(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(10)
        return httpx.Response(200)

    transport = httpx.MockTransport(answer_late)
    async with httpx.AsyncClient(transport=transport) as client:
        with pytest.raises(ToolError, match="no answer"):
            await fetch(
                client,
                URL,
                params={},
                timeout_seconds=0.01,
                retries=0,
            )


async def test_client_uses_the_user_agent_of_the_settings() -> None:
    async with build_client(NetworkSettings(user_agent="test")) as client:
        assert client.headers["User-Agent"] == "test"


async def test_tor_sends_the_traffic_through_its_proxy() -> None:
    received = []

    async def refuse(
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        received.append(await reader.read(1))
        writer.close()

    proxy = await asyncio.start_server(refuse, "127.0.0.1", 0)
    port = proxy.sockets[0].getsockname()[1]
    tor = TorSettings(enabled=True, proxy_url=f"socks5://127.0.0.1:{port}")

    async with proxy, build_client(NetworkSettings(tor=tor)) as client:
        with pytest.raises(ToolError, match="failed"):
            await fetch(
                client,
                URL,
                params={},
                timeout_seconds=5.0,
                retries=0,
            )

    # The first byte of SOCKS is its version.
    assert received == [b"\x05"]
