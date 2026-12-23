from typing import Any
from unittest.mock import create_autospec

import pytest

from config.sections.tools import DnsSettings, ToolsSettings
from core.exceptions import ToolError
from core.tools.contract.models import Item
from core.tools.contract.tool import tool
from core.tools.gateways.network import Network
from tests.support.builders import load_defaults, make_item


@pytest.fixture
def network() -> Any:
    return create_autospec(Network, instance=True)


@pytest.fixture
def tools_settings() -> ToolsSettings:
    return load_defaults().tools


class TestTool:
    def test_takes_its_name_and_description_from_the_function(self) -> None:
        # Arrange
        async def lookup() -> list[Item]:
            """Looks up."""
            return []

        # Act
        made = tool(lookup)

        # Assert
        assert made.name == "lookup"
        assert made.description == "Looks up."


class TestExecute:
    async def test_returns_what_it_found_and_with_what(
        self,
        network: Any,
        tools_settings: ToolsSettings,
    ) -> None:
        # Arrange
        @tool
        async def lookup(name: str) -> list[Item]:
            """Looks up.

            Args:
                name: The name.
            """
            return [make_item(name=name)]

        params = {"name": "example.com"}

        # Act
        result = await lookup.execute(params, network, tools_settings)

        # Assert
        assert result.tool == "lookup"
        assert result.params == params
        assert result.results == [make_item(name="example.com")]
        assert result.error is None

    async def test_gives_the_network_and_the_settings_of_the_tool(
        self,
        network: Any,
        tools_settings: ToolsSettings,
    ) -> None:
        # Arrange
        given: list[Any] = []

        @tool
        async def lookup(net: Network, settings: DnsSettings) -> list[Item]:
            """Looks up."""
            given.extend([net, settings])
            return []

        # Act
        await lookup.execute({}, network, tools_settings)

        # Assert
        assert given == [network, tools_settings.dns]

    async def test_a_tool_error_keeps_what_was_found_before(
        self,
        network: Any,
        tools_settings: ToolsSettings,
    ) -> None:
        # Arrange
        @tool
        async def lookup() -> list[Item]:
            """Looks up."""
            raise ToolError("cut", [make_item()])

        # Act
        result = await lookup.execute({}, network, tools_settings)

        # Assert
        assert result.error == "cut"
        assert result.results == [make_item()]

    async def test_a_bug_of_the_tool_does_not_stop_the_agent(
        self,
        network: Any,
        tools_settings: ToolsSettings,
    ) -> None:
        # Arrange
        @tool
        async def lookup() -> list[Item]:
            """Looks up."""
            raise KeyError("oops")

        # Act
        result = await lookup.execute({}, network, tools_settings)

        # Assert
        assert result.error == "unexpected error: 'oops'"
        assert result.results == []
