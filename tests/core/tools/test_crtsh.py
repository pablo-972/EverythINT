from datetime import UTC, datetime

import httpx
import pytest

from config.sections.tools import ToolsSettings
from core.exceptions import ToolError
from core.tools import client as client_module
from core.tools.crtsh import CrtshTool, Subdomain
from tests.fake_web import FakeWeb, saved_answer


SAVED_ANSWER = "crtsh_example_com.json"


async def search(web: FakeWeb, query: str = "example.com") -> list[Subdomain]:
    async with web.client() as client:
        return await CrtshTool(client, ToolsSettings()).search(query)


async def test_only_names_of_the_domain_are_kept() -> None:
    """The saved answer also has emails, free text and m.testexample.com."""
    subdomains = await search(FakeWeb(saved_answer(SAVED_ANSWER)))

    assert [subdomain.name for subdomain in subdomains] == [
        "dev.example.com",
        "emudhra-lab.example.com",
        "example.com",
        "m.example.com",
        "products.example.com",
        "support.example.com",
        "www.example.com",
    ]


async def test_dates_are_those_of_the_first_and_last_certificates() -> None:
    subdomains = await search(FakeWeb(saved_answer(SAVED_ANSWER)))

    www = next(s for s in subdomains if s.name == "www.example.com")
    assert www.first_seen == datetime(2014, 11, 6, tzinfo=UTC)
    assert www.last_seen == datetime(2025, 12, 2, tzinfo=UTC)


async def test_domain_without_certificates_gives_nothing() -> None:
    assert await search(FakeWeb(httpx.Response(200, json=[]))) == []


async def test_not_found_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(client_module, "HTTP_RETRY_DELAY", 0)
    web = FakeWeb(httpx.Response(404), saved_answer(SAVED_ANSWER))

    assert len(await search(web)) == 7


async def test_domain_is_cleaned_before_asking() -> None:
    web = FakeWeb(httpx.Response(200, json=[]))

    await search(web, " Example.COM. ")

    assert web.requests[0].url.params["q"] == "example.com"


@pytest.mark.parametrize(
    "query",
    ["", "example", "%.com", "a@example.com", "https://example.com", "a b.com"],
)
async def test_what_is_not_a_domain_is_never_sent(query: str) -> None:
    web = FakeWeb()

    with pytest.raises(ToolError, match="not a domain"):
        await search(web, query)

    assert not web.requests


@pytest.mark.parametrize("content", ["<html>busy</html>", '[{"id": 1}]', ""])
async def test_unexpected_answer_is_an_error(content: str) -> None:
    web = FakeWeb(httpx.Response(200, text=content))

    with pytest.raises(ToolError, match="not valid"):
        await search(web)
