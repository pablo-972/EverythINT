import asyncio
from typing import Any

import httpx2
import pytest

from config.sections.tools import IpWhoisSettings
from core.exceptions import ToolError
from core.tools.ips.ip_whois import ip_whois
from tests.conftest import NetworkFactory


SETTINGS = IpWhoisSettings(max_seconds=5)

IPV4 = "192.0.2.1"
IPV6 = "2001:db8::1"

# The lists of IANA: which registry has each block.
IANA_LISTS = {
    "/rdap/ipv4.json": ["192.0.2.0/24", "https://ipv4.test/"],
    "/rdap/ipv6.json": ["2001:db8::/32", "https://ipv6.test/"],
}


class FakeRegistry:
    """IANA, and the registry of every block, which always gives the same
    answer."""

    def __init__(self, answer: httpx2.Response) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "data.iana.org":
            block, server = IANA_LISTS[request.url.path]
            services = [[[block], [server]]]
            return httpx2.Response(200, json={"services": services})

        self.asked.append(str(request.url))
        return self.answer


def registration(**fields: Any) -> FakeRegistry:
    return FakeRegistry(httpx2.Response(200, json=fields))


def entity(
    name: str,
    *,
    kind: str = "org",
    role: str = "registrant",
    entities: list[Any] | None = None,
    fields: list[Any] | None = None,
) -> dict[str, Any]:
    """Someone in a registration, with its jCard."""
    if entities is None:
        entities = []
    if fields is None:
        fields = []

    card = [["fn", {}, "text", name], ["kind", {}, "text", kind]]
    return {
        "roles": [role],
        "vcardArray": ["vcard", card + fields],
        "entities": entities,
    }


class TestIpWhois:
    async def test_describes_the_block_of_the_address(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        registry = registration(
            startAddress="192.0.2.0",
            endAddress="192.0.2.255",
            cidr0_cidrs=[{"v4prefix": "192.0.2.0", "length": 24}],
            name="TEST-NET",
            country="es",
            entities=[entity("Example Inc.")],
            events=[
                {
                    "eventAction": "last changed",
                    "eventDate": "2024-05-06T00:00:00Z",
                },
                {
                    "eventAction": "registration",
                    "eventDate": "2011-08-10T23:12:35Z",
                },
            ],
        )
        network = make_network(registry)

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert {item.name for item in items} == {IPV4}
        assert [(item.type, item.value) for item in items] == [
            ("range", "192.0.2.0/24"),
            ("network", "TEST-NET"),
            ("holder", "Example Inc."),
            ("country", "ES"),
            ("registered", "2011-08-10"),
        ]

    @pytest.mark.parametrize(
        ("ip", "asked"),
        [
            (IPV4, "https://ipv4.test/ip/192.0.2.1"),
            (IPV6, "https://ipv6.test/ip/2001:db8::1"),
        ],
    )
    async def test_asks_the_registry_of_its_block(
        self,
        make_network: NetworkFactory,
        ip: str,
        asked: str,
    ) -> None:
        # Arrange
        registry = registration(name="TEST-NET")
        network = make_network(registry)

        # Act
        await ip_whois.function(network, SETTINGS, ip)

        # Assert
        assert registry.asked == [asked]

    async def test_reads_the_range_of_an_ipv6_address(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        registry = registration(
            cidr0_cidrs=[{"v6prefix": "2001:db8::", "length": 32}],
        )
        network = make_network(registry)

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV6)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("range", "2001:db8::/32"),
        ]

    async def test_gives_the_first_and_last_address_without_a_prefix(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        registry = registration(
            startAddress="192.0.2.0",
            endAddress="192.0.2.255",
        )
        network = make_network(registry)

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("range", "192.0.2.0 - 192.0.2.255"),
        ]

    async def test_a_name_that_is_only_the_range_is_not_kept(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        registry = registration(
            startAddress="192.0.2.0",
            endAddress="192.0.2.255",
            name="192.0.2.0 - 192.0.2.255",
        )
        network = make_network(registry)

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [item.type for item in items] == ["range"]

    async def test_finds_the_holder_under_its_maintainer(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        holder = entity("Example Inc.")
        maintainer = entity("EXAMPLE-MNT", kind="group", entities=[holder])
        network = make_network(registration(entities=[maintainer]))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("holder", "Example Inc."),
            ("contact", "registrant: EXAMPLE-MNT"),
        ]

    @pytest.mark.parametrize(
        ("someone", "contact"),
        [
            (entity("Jane Doe", kind="individual"), "registrant: Jane Doe"),
            (entity("Example Support", role="abuse"), "abuse: Example Support"),
        ],
        ids=["a person", "another role"],
    )
    async def test_who_is_not_the_organization_that_holds_it_is_a_contact(
        self,
        make_network: NetworkFactory,
        someone: dict[str, Any],
        contact: str,
    ) -> None:
        # Arrange
        network = make_network(registration(entities=[someone]))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("contact", contact),
        ]

    async def test_someone_without_a_card_is_not_kept(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        someone = {"roles": ["registrant"], "handle": "JD1-TEST"}
        network = make_network(registration(entities=[someone]))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert items == []

    async def test_keeps_how_to_reach_the_holder(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        label = {"label": "1 Main Street\nSpringfield"}
        holder = entity(
            "Example Inc.",
            fields=[
                ["adr", label, "text", ["", "", "", "", "", "", ""]],
                ["tel", {"type": ["work", "voice"]}, "uri", "tel:+1-555-0100"],
                ["tel", {"type": "fax"}, "text", "+1-555-0199"],
                ["email", {}, "text", "info@example.com"],
                ["email", {"pref": "1"}, "text", "info@example.com"],
            ],
        )
        network = make_network(registration(entities=[holder]))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("holder", "Example Inc."),
            ("address", "1 Main Street, Springfield"),
            ("phone", "+1-555-0100"),
            ("email", "info@example.com"),
        ]

    async def test_a_contact_keeps_its_details_with_its_name(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        street = ["1 Main Street", "Floor 2"]
        parts = ["", "", street, "Springfield", "", "", ""]
        person = entity(
            "Jane Doe",
            kind="individual",
            role="technical",
            fields=[
                ["tel", {}, "text", "+1-555-0100"],
                ["email", {}, "text", "jane@example.com"],
                ["adr", {}, "text", parts],
            ],
        )
        holder = entity("Example Inc.", entities=[person])
        network = make_network(registration(entities=[holder]))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("holder", "Example Inc."),
            (
                "contact",
                "technical: Jane Doe · +1-555-0100 · jane@example.com · "
                "1 Main Street, Floor 2, Springfield",
            ),
        ]

    async def test_finds_nothing_when_the_registry_does_not_have_it(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeRegistry(httpx2.Response(404)))

        # Act
        items = await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert items == []

    async def test_an_error_code_of_the_registry_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeRegistry(httpx2.Response(503)))

        # Act
        with pytest.raises(ToolError) as raised:
            await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert "503" in str(raised.value)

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
            await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert str(raised.value) == "no route"

    async def test_an_error_page_of_iana_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        page = httpx2.Response(200, text="<html>")
        network = make_network(lambda request: page)

        # Act
        with pytest.raises(ToolError) as raised:
            await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert str(raised.value) == "the answer is not the expected JSON"

    async def test_an_error_page_of_the_registry_is_a_tool_error(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        page = httpx2.Response(200, text="<html>")
        network = make_network(FakeRegistry(page))

        # Act
        with pytest.raises(ToolError) as raised:
            await ip_whois.function(network, SETTINGS, IPV4)

        # Assert
        assert str(raised.value) == "the answer is not the expected JSON"

    async def test_stops_when_the_lookup_takes_too_long(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        async def never_answer(request: httpx2.Request) -> httpx2.Response:
            await asyncio.sleep(60)
            return httpx2.Response(200)

        network = make_network(never_answer)
        settings = IpWhoisSettings(max_seconds=0.01)

        # Act
        with pytest.raises(ToolError) as raised:
            await ip_whois.function(network, settings, IPV4)

        # Assert
        assert str(raised.value) == "no answer in 0.01 seconds"
