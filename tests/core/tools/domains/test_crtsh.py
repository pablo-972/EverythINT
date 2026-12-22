import asyncio
from typing import Any

import httpx2
import pytest

from config.sections.tools import CrtshSettings
from core.exceptions import NetworkError, ToolError
from core.tools.domains.crtsh import crtsh
from tests.conftest import NetworkFactory


def make_settings(**changes: Any) -> CrtshSettings:
    values: dict[str, Any] = {
        "url": "https://crt.test/",
        "timeout_seconds": 5,
        "max_seconds": 5,
        "tries": 3,
        "wait_seconds": 0,
        "max_related_names": 1,
    }
    return CrtshSettings(**{**values, **changes})


class FakeService:
    """Answers each request with the next response. The last one repeats."""

    def __init__(self, *responses: httpx2.Response) -> None:
        self.responses = list(responses)
        self.calls = 0

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.calls += 1
        if len(self.responses) > 1:
            return self.responses.pop(0)

        return self.responses[0]


def certificates(*names: str) -> httpx2.Response:
    """One certificate per text, with a name per line."""
    return httpx2.Response(200, json=[{"name_value": text} for text in names])


class TestCrtsh:
    async def test_finds_the_subdomains_once_and_sorted(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(
            certificates("www.example.com\n*.example.com", "a.example.com"),
        )
        network = make_network(service)

        # Act
        items = await crtsh.function(network, make_settings(), "example.com")

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("subdomain", "a.example.com"),
            ("subdomain", "www.example.com"),
        ]

    async def test_ignores_the_emails_and_texts_of_a_certificate(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(certificates("admin@example.com\nExample Inc"))
        network = make_network(service)

        # Act
        items = await crtsh.function(network, make_settings(), "example.com")

        # Assert
        assert items == []

    async def test_relates_the_other_domains_of_a_certificate(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(certificates("example.com\nexample.net"))
        network = make_network(service)

        # Act
        items = await crtsh.function(network, make_settings(), "example.com")

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("related_domain", "example.net"),
        ]

    async def test_does_not_relate_the_domains_of_a_shared_certificate(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(certificates("example.com\na.net\nb.net"))
        network = make_network(service)
        settings = make_settings(max_related_names=1)

        # Act
        items = await crtsh.function(network, settings, "example.com")

        # Assert
        assert items == []

    @pytest.mark.parametrize(
        "failure",
        [
            httpx2.Response(503),
            httpx2.Response(404),
            httpx2.Response(200, text="<html>overloaded</html>"),
        ],
    )
    async def test_tries_again_after_a_temporary_failure(
        self,
        make_network: NetworkFactory,
        failure: httpx2.Response,
    ) -> None:
        # Arrange
        service = FakeService(failure, certificates("www.example.com"))
        network = make_network(service)

        # Act
        items = await crtsh.function(network, make_settings(), "example.com")

        # Assert
        assert len(items) == 1
        assert service.calls == 2

    async def test_does_not_try_again_after_a_rejected_request(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(httpx2.Response(400))
        network = make_network(service)

        # Act
        with pytest.raises(NetworkError) as raised:
            await crtsh.function(network, make_settings(), "example.com")

        # Assert
        assert raised.value.status_code == 400
        assert service.calls == 1

    async def test_gives_up_after_its_tries(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        service = FakeService(httpx2.Response(200, text="not JSON"))
        network = make_network(service)

        # Act
        with pytest.raises(ToolError, match="not the expected JSON"):
            await crtsh.function(
                network,
                make_settings(tries=2),
                "example.com",
            )

        # Assert
        assert service.calls == 2

    async def test_stops_when_the_whole_search_takes_too_long(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        async def never_answer(request: httpx2.Request) -> httpx2.Response:
            await asyncio.sleep(60)
            return httpx2.Response(200)

        network = make_network(never_answer)
        settings = make_settings(max_seconds=0.01)

        # Act
        with pytest.raises(ToolError) as raised:
            await crtsh.function(network, settings, "example.com")

        # Assert
        assert str(raised.value) == "no answer in 0.01 seconds"
