from typing import Any
from unittest.mock import create_autospec

import pytest

from core.exceptions import ToolError
from core.tools.dorks.google import is_check, search_google
from core.tools.gateways.browser import Browser
from tests.support.builders import load_defaults


SETTINGS = load_defaults().tools.web_search.model_copy(
    update={"link_seconds": 0},
)

CAPTCHA = "https://www.google.com/sorry/index?continue=x"

# Where each link goes. Google does not say the one of any other.
TARGETS = {"/goto?url=a": "https://a.com/", "/goto?url=captcha": CAPTCHA}


def make_browser(
    *results: dict[str, str],
    has_results: bool = True,
) -> Any:
    """With that page of results, whose links redirect to their target."""
    browser = create_autospec(Browser, instance=True)
    browser.read.return_value = {
        "has_results": has_results,
        "results": list(results),
    }
    browser.find_target.side_effect = lambda link, **_: TARGETS.get(link)
    return browser


def make_found(
    link: str, title: str = "A", snippet: str = ""
) -> dict[str, str]:
    return {
        "link": link,
        "shown": "b.com > page",
        "title": title,
        "snippet": snippet,
    }


class TestSearchGoogle:
    async def test_asks_for_the_dork(self) -> None:
        # Arrange
        browser = make_browser(has_results=False)

        # Act
        items = await search_google(browser, SETTINGS, '"a&b" site:c.com')

        # Assert
        assert items == []
        assert browser.read.await_args.args[0] == (
            "https://www.google.com/search?q=%22a%26b%22+site%3Ac.com"
        )

    async def test_gives_the_texts_of_each_page_with_its_address(self) -> None:
        # Arrange
        found = make_found("/goto?url=a", "A\n page", "Some  text")
        browser = make_browser(found, found)

        # Act
        items = await search_google(browser, SETTINGS, "a")

        # Assert
        assert [(item.name, item.type, item.value) for item in items] == [
            ("https://a.com/", "title", "A page"),
            ("https://a.com/", "snippet", "Some text"),
        ]

    @pytest.mark.parametrize("link", ["/goto?url=lost", "/goto?url=captcha"])
    async def test_asks_no_more_when_google_checks_who_asks(
        self,
        link: str,
    ) -> None:
        # Arrange
        browser = make_browser(
            make_found("/goto?url=a", "A"),
            make_found(link, "B"),
            make_found("/goto?url=a", "C"),
        )

        # Act
        items = await search_google(browser, SETTINGS, "a")

        # Assert
        assert [item.name for item in items] == [
            "https://a.com/",
            "b.com > page",
            "b.com > page",
        ]
        assert browser.find_target.await_count == 2

    @pytest.mark.parametrize(
        "answer",
        [{"has_results": True, "results": []}, {"results": [{"url": "x"}]}],
        ids=["results it cannot read", "another shape"],
    )
    async def test_an_unknown_page_is_a_tool_error(self, answer: Any) -> None:
        # Arrange
        browser = make_browser()
        browser.read.return_value = answer

        # Act
        with pytest.raises(ToolError) as raised:
            await search_google(browser, SETTINGS, "a")

        # Assert
        assert "not the expected one" in str(raised.value)


class TestIsCheck:
    @pytest.mark.parametrize(
        ("url", "expected"),
        [
            ("https://www.google.com/sorry/index?continue=x", True),
            ("https://consent.google.com/m?continue=x", True),
            ("https://www.google.com/search?q=/sorry/", False),
        ],
    )
    def test_is_the_captcha_or_the_cookies(
        self,
        url: str,
        expected: bool,
    ) -> None:
        # Act
        result = is_check(url)

        # Assert
        assert result is expected
