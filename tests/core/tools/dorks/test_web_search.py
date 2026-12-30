from typing import Any
from unittest.mock import create_autospec
from urllib.parse import parse_qs, urlsplit

import pytest

from core.exceptions import ToolError
from core.tools.dorks.web_search import web_search
from core.tools.gateways.browser import Browser
from tests.support.builders import load_defaults


SETTINGS = load_defaults().tools.web_search

EMPTY: dict[str, Any] = {
    "words": "",
    "phrases": [],
    "sites": [],
    "filetypes": [],
    "in_title": [],
    "in_url": [],
    "in_text": [],
    "exclude_words": [],
    "exclude_sites": [],
    "after": "",
    "before": "",
}


@pytest.fixture
def browser() -> Any:
    """Its page has no results."""
    mock = create_autospec(Browser, instance=True)
    mock.read.return_value = {"has_results": False, "results": []}
    return mock


class TestWebSearch:
    async def test_searches_the_dork_of_its_filters(
        self,
        browser: Any,
    ) -> None:
        # Arrange
        params = {**EMPTY, "words": "malaria", "sites": ["who.int"]}

        # Act
        await web_search.function(browser, SETTINGS, **params)

        # Assert
        url = urlsplit(browser.read.await_args.args[0])
        assert parse_qs(url.query) == {"q": ["malaria site:who.int"]}

    async def test_opens_nothing_with_nothing_to_search_for(
        self,
        browser: Any,
    ) -> None:
        # Act
        with pytest.raises(ToolError):
            await web_search.function(browser, SETTINGS, **EMPTY)

        # Assert
        browser.read.assert_not_awaited()

    def test_drops_the_empty_texts_of_the_model(self) -> None:
        # Act
        params = web_search.params.model_validate(
            {**EMPTY, "phrases": [""], "sites": [""], "filetypes": [""]},
        )

        # Assert
        assert params.model_dump() == EMPTY
