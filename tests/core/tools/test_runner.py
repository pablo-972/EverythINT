from typing import Any
from unittest.mock import create_autospec

import pytest

from core.db.cache import ToolCache
from core.models.results import Item
from core.tools.gateways.browser import Browser
from core.tools.gateways.network import Network
from core.tools.runner import ToolRunner
from core.tools.tool import Tool, tool
from tests.support.builders import load_defaults, make_item, make_result


@pytest.fixture
def cache() -> Any:
    return create_autospec(ToolCache, instance=True)


@pytest.fixture
def runner(cache: Any) -> ToolRunner:
    network = create_autospec(Network, instance=True)
    browser = create_autospec(Browser, instance=True)
    return ToolRunner(network, browser, cache, load_defaults().tools)


@pytest.fixture
def lookup() -> Tool:
    @tool
    async def lookup() -> list[Item]:
        """Looks up."""
        return [make_item("from the tool")]

    return lookup


class TestToolRunner:
    async def test_runs_the_tool_and_keeps_its_result(
        self,
        runner: ToolRunner,
        cache: Any,
        lookup: Tool,
    ) -> None:
        # Arrange
        cache.find.return_value = None

        # Act
        result = await runner.run(lookup, {})

        # Assert
        assert result.results == [make_item("from the tool")]
        cache.save.assert_awaited_once_with(result)

    async def test_does_not_run_a_tool_that_is_in_the_cache(
        self,
        runner: ToolRunner,
        cache: Any,
        lookup: Tool,
    ) -> None:
        # Arrange
        cached = make_result(make_item("from the cache"))
        cache.find.return_value = cached

        # Act
        result = await runner.run(lookup, {})

        # Assert
        assert result is cached
        cache.save.assert_not_awaited()
