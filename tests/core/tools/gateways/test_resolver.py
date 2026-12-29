import httpx2
import pytest
from dns import rcode

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.gateways.resolver import ask_dns
from tests.conftest import NetworkFactory
from tests.support.fakes import FakeDnsServer


SETTINGS = DnsSettings(
    url="https://dns.test/dns-query",
    timeout_seconds=5,
    max_concurrent=2,
)


class TestAskDns:
    async def test_a_name_that_does_not_exist_is_an_answer(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeDnsServer({}, status=rcode.NXDOMAIN))

        # Act
        answer = await ask_dns(network, SETTINGS, "no.example.com", "A")

        # Assert
        assert answer.rcode() == rcode.NXDOMAIN

    async def test_a_bad_status_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeDnsServer({}, status=rcode.SERVFAIL))

        # Act
        with pytest.raises(ToolError) as raised:
            await ask_dns(network, SETTINGS, "example.com", "A")

        # Assert
        assert str(raised.value) == "DNS status SERVFAIL"

    async def test_a_name_too_long_for_dns_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeDnsServer({}))
        name = "x" * 64 + ".com"

        # Act and assert
        with pytest.raises(ToolError):
            await ask_dns(network, SETTINGS, name, "A")

    async def test_an_error_page_is_a_tool_error_of_one_line(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        page = httpx2.Response(503, text="<html>\nbusy\n</html>")
        network = make_network(lambda request: page)

        # Act
        with pytest.raises(ToolError) as raised:
            await ask_dns(network, SETTINGS, "example.com", "A")

        # Assert
        assert "503" in str(raised.value)
        assert "\n" not in str(raised.value)

    async def test_an_answer_that_is_not_dns_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        page = httpx2.Response(200, text="<html>")
        network = make_network(lambda request: page)

        # Act and assert
        with pytest.raises(ToolError):
            await ask_dns(network, SETTINGS, "example.com", "A")
