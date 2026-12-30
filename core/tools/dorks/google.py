import asyncio
from enum import StrEnum
from typing import Any
from urllib.parse import urlencode, urlsplit

from pydantic import BaseModel, ValidationError

from config.sections.tools import WebSearchSettings
from core.exceptions import ToolError
from core.models.results import Item
from core.tools.gateways.browser import Browser
from core.utils.lists import unique
from core.utils.text import join_lines


SEARCH_URL = "https://www.google.com/search"

UNKNOWN_PAGE = "the page of results is not the expected one"

# The end of a page of results, also of one without any: what is before it is
# already there.
READY = "#botstuff"

# Each result is a link with its title in it. Google hides its address: the
# link goes through one of its own, and what it shows is cut. Without any
# result there is no #rso.
READ_RESULTS = """
() => {
    const titles = document.querySelectorAll("#rso a h3");
    return {
        has_results: document.querySelector("#rso") !== null,
        results: Array.from(titles, (title) => {
            const link = title.closest("a");
            const block = title.closest("[data-hveid]");
            const text = block?.querySelector("[data-sncf='1'], .VwiC3b");
            return {
                link: link.href,
                shown: link.querySelector("cite")?.innerText ?? link.href,
                title: title.innerText,
                snippet: text?.innerText ?? "",
            };
        }),
    };
}
"""


class WebResult(StrEnum):
    """The kinds of results the dork tools return, as the type of each Item,
    whose name is the address of the page. The reports show these values, so
    changing one changes their output."""

    TITLE = "title"
    SNIPPET = "snippet"
    """The piece of the page that the search engine shows."""


class Found(BaseModel):
    link: str
    shown: str
    """Its address as Google shows it: github.com > torvalds > lin..."""

    title: str
    snippet: str


class ResultsPage(BaseModel):
    """What READ_RESULTS gives."""

    has_results: bool
    results: list[Found]


async def search_google(
    browser: Browser,
    settings: WebSearchSettings,
    dork: str,
) -> list[Item]:
    """The first page of results: the title and the text of each one, in the
    name of its address."""
    answer = await browser.read(
        f"{SEARCH_URL}?{urlencode({'q': dork})}",
        READ_RESULTS,
        ready=READY,
        is_check=is_check,
        timeout_seconds=settings.timeout_seconds,
        check_seconds=settings.captcha_seconds,
        wait_seconds=settings.wait_seconds,
    )
    results = _read_page(answer)
    addresses = await _find_addresses(browser, settings, results)

    items = []
    for address, result in zip(addresses, results, strict=True):
        title = join_lines(result.title)
        snippet = join_lines(result.snippet)
        items.append(Item(name=address, type=WebResult.TITLE, value=title))
        if snippet:
            type_ = WebResult.SNIPPET
            items.append(Item(name=address, type=type_, value=snippet))

    # Google may show a page twice, such as one with its sections.
    return unique(items)


def is_check(url: str) -> bool:
    """Whether Google asks for a person: its captcha, or its question about
    the cookies."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    return parts.path.startswith("/sorry/") or host.startswith("consent.")


def _read_page(answer: Any) -> list[Found]:
    """Its results. If Google changes its page they cannot be read, which is
    a failure, and not a search that found nothing."""
    try:
        page = ResultsPage.model_validate(answer)
    except ValidationError as exc:
        raise ToolError(UNKNOWN_PAGE) from exc
    if page.has_results and not page.results:
        raise ToolError(UNKNOWN_PAGE)

    return page.results


async def _find_addresses(
    browser: Browser,
    settings: WebSearchSettings,
    results: list[Found],
) -> list[str]:
    """The address of each result. After some links Google checks who asks:
    it is left alone, and the rest keep the address it shows."""
    addresses = [result.shown for result in results]
    for index, result in enumerate(results):
        await asyncio.sleep(settings.link_seconds)
        target = await browser.find_target(
            result.link,
            timeout_seconds=settings.timeout_seconds,
        )
        if target is None or is_check(target):
            break
        addresses[index] = target

    return addresses
