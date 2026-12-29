import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, create_autospec

import httpx2
import pytest
from asyncwhois.errors import NotFoundError, WhoIsError

from config.sections.tools import WhoisSettings
from core.exceptions import ToolError
from core.tools.domains.whois import whois
from core.tools.gateways.network import Network
from tests.conftest import NetworkFactory


def make_settings(**changes: Any) -> WhoisSettings:
    values: dict[str, Any] = {
        "timeout_seconds": 3,
        "max_seconds": 5,
        "closed_registries": ["es"],
    }
    return WhoisSettings(**{**values, **changes})


SETTINGS = make_settings()


@pytest.fixture
def look_up(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """In place of the registries."""
    mock = AsyncMock()
    monkeypatch.setattr("core.tools.domains.whois._look_up", mock)
    return mock


@pytest.fixture
def network() -> Any:
    return create_autospec(Network, instance=True)


class TestWhois:
    async def test_keeps_the_registration_in_the_name_of_its_domain(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.return_value = {
            "domain_name": "EXAMPLE.COM",
            "registrar": "Registrar Inc.",
            "created": datetime(1997, 9, 15, 4, 0, tzinfo=UTC),
            "name_servers": ["NS1.EXAMPLE.COM"],
            "status": ["clientTransferProhibited"],
        }

        # Act
        items = await whois.function(network, SETTINGS, "www.example.com")

        # Assert
        assert {item.name for item in items} == {"example.com"}
        assert [(item.type, item.value) for item in items] == [
            ("registrar", "Registrar Inc."),
            ("registered", "1997-09-15"),
            ("ns", "ns1.example.com"),
            ("registry_status", "client transfer prohibited"),
        ]

    async def test_joins_the_pieces_of_the_address(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.return_value = {
            "registrant_address": "1 Main Street",
            "registrant_city": "New York",
            "registrant_state": "New York",
            "registrant_zipcode": None,
            "registrant_country": "US",
        }

        # Act
        items = await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("address", "1 Main Street, New York, New York, US"),
        ]

    async def test_keeps_the_contact_of_the_holder(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.return_value = {
            "registrant_name": "Jane Doe",
            "registrant_email": "jane@example.com",
            "registrant_phone": "tel:+1.5555550100",
        }

        # Act
        items = await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("holder", "Jane Doe"),
            ("phone", "+1.5555550100"),
            ("email", "jane@example.com"),
        ]

    async def test_says_that_a_domain_is_not_registered(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.side_effect = NotFoundError("no match")

        # Act
        items = await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("status", "not registered"),
        ]

    @pytest.mark.parametrize(
        "failure",
        [
            WhoIsError("refused"),
            httpx2.ConnectError("refused"),
            OSError("refused"),
        ],
    )
    async def test_a_failure_of_the_registry_is_a_tool_error(
        self,
        look_up: AsyncMock,
        network: Any,
        failure: Exception,
    ) -> None:
        # Arrange
        look_up.side_effect = failure

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert str(raised.value) == "refused"

    async def test_an_error_page_of_iana_is_a_tool_error(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.side_effect = json.JSONDecodeError("no value", "<html>", 0)

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert str(raised.value) == "the answer is not the expected JSON"

    async def test_an_error_page_of_the_registry_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def answer(request: httpx2.Request) -> httpx2.Response:
            if request.url.host == "data.iana.org":
                services = [[["com"], ["https://registry.test/"]]]
                return httpx2.Response(200, json={"services": services})

            return httpx2.Response(200, text="<html>")

        network = make_network(answer)

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, SETTINGS, "example.com")

        # Assert
        assert str(raised.value) == "the answer is not the expected JSON"

    async def test_stops_when_the_lookup_takes_too_long(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        async def never_answer(*_: Any) -> None:
            await asyncio.sleep(60)

        look_up.side_effect = never_answer
        settings = make_settings(max_seconds=0.01)

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, settings, "example.com")

        # Assert
        assert str(raised.value) == "no answer in 0.01 seconds"

    async def test_says_the_limit_of_a_request_that_takes_too_long(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.side_effect = TimeoutError
        settings = make_settings(timeout_seconds=3, max_seconds=5)

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, settings, "example.com")

        # Assert
        assert str(raised.value) == "no answer in 3 seconds"

    @pytest.mark.parametrize("domain", ["example.es", "www.example.com.es"])
    async def test_does_not_ask_a_closed_registry(
        self,
        look_up: AsyncMock,
        network: Any,
        domain: str,
    ) -> None:
        # Arrange
        settings = make_settings(closed_registries=["es"])

        # Act
        with pytest.raises(ToolError) as raised:
            await whois.function(network, settings, domain)

        # Assert
        assert "the registry of .es only answers" in str(raised.value)
        look_up.assert_not_awaited()

    async def test_asks_a_registry_that_is_no_longer_closed(
        self,
        look_up: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        look_up.return_value = {"registrant_name": "Example"}
        settings = make_settings(closed_registries=[])

        # Act
        items = await whois.function(network, settings, "example.es")

        # Assert
        assert [item.value for item in items] == ["Example"]
