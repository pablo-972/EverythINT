import httpx2
import pytest
from dns import rcode

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.ips.reverse_dns import reverse_dns
from tests.conftest import NetworkFactory
from tests.support.fakes import FakeDnsServer


SETTINGS = DnsSettings(
    url="https://dns.test/dns-query",
    timeout_seconds=5,
    max_concurrent=2,
)

IPV4 = "192.0.2.1"
IPV4_NAME = "1.2.0.192.in-addr.arpa"
IPV6 = "2001:db8::1"
IPV6_NAME = f"1.{'0.' * 23}8.b.d.0.1.0.0.2.ip6.arpa"


class TestReverseDns:
    @pytest.mark.parametrize(
        ("ip", "name"),
        [(IPV4, IPV4_NAME), (IPV6, IPV6_NAME)],
    )
    async def test_finds_the_hostname_of_the_address(
        self,
        make_network: NetworkFactory,
        ip: str,
        name: str,
    ) -> None:
        # Arrange
        record = f"{name} PTR mail.example.com."
        network = make_network(FakeDnsServer({f"{name} PTR": [record]}))

        # Act
        items = await reverse_dns.function(network, SETTINGS, ip)

        # Assert
        assert [(item.name, item.type, item.value) for item in items] == [
            (ip, "hostname", "mail.example.com"),
        ]

    async def test_keeps_every_hostname_but_not_the_alias_on_the_way(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        alias = "1.0-25.2.0.192.in-addr.arpa"
        records = [
            f"{IPV4_NAME} CNAME {alias}.",
            f"{alias} PTR www.example.com.",
            f"{alias} PTR mail.example.com.",
        ]
        network = make_network(FakeDnsServer({f"{IPV4_NAME} PTR": records}))

        # Act
        items = await reverse_dns.function(network, SETTINGS, IPV4)

        # Assert
        assert [item.value for item in items] == [
            "www.example.com",
            "mail.example.com",
        ]

    @pytest.mark.parametrize("status", [rcode.NXDOMAIN, rcode.NOERROR])
    async def test_an_address_without_a_hostname_gives_nothing(
        self,
        make_network: NetworkFactory,
        status: rcode.Rcode,
    ) -> None:
        # Arrange
        network = make_network(FakeDnsServer({}, status=status))

        # Act
        items = await reverse_dns.function(network, SETTINGS, IPV4)

        # Assert
        assert items == []

    async def test_no_answer_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def fail(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("no route")

        network = make_network(fail)

        # Act
        with pytest.raises(ToolError) as raised:
            await reverse_dns.function(network, SETTINGS, IPV4)

        # Assert
        assert str(raised.value) == "no route"
