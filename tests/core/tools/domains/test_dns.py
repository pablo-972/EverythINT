import base64

import httpx2
import pytest

# As in the tool: dns is also the name of the tool.
from dns import message, rcode, rrset

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.domains.dns import dns
from tests.conftest import NetworkFactory


SETTINGS = DnsSettings(
    url="https://dns.test/dns-query",
    timeout_seconds=5,
    max_concurrent=2,
)


class FakeServer:
    """A DNS over HTTPS server with these records: "<name> <type>" and the
    text of the answer. The rest is the status given."""

    def __init__(
        self,
        records: dict[str, list[str]],
        status: rcode.Rcode = rcode.NOERROR,
    ) -> None:
        self.records = records
        self.status = status

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        query = message.from_wire(self._read_wire(request))
        question = query.question[0]
        name = question.name.to_text(omit_final_dot=True)
        answer = message.make_response(query)

        key = f"{name} {question.rdtype.name}"
        if key in self.records:
            for line in self.records[key]:
                answer.answer.append(self._parse(line))
        else:
            answer.set_rcode(self.status)

        headers = {"Content-Type": "application/dns-message"}
        return httpx2.Response(200, content=answer.to_wire(), headers=headers)

    def _read_wire(self, request: httpx2.Request) -> bytes:
        if request.method == "POST":
            return request.content

        return base64.urlsafe_b64decode(request.url.params["dns"] + "===")

    def _parse(self, line: str) -> rrset.RRset:
        name, type_, value = line.split(" ", 2)
        return rrset.from_text(f"{name}.", 60, "IN", type_, value)


class TestDns:
    @pytest.mark.parametrize(
        ("type_", "record", "expected"),
        [
            ("A", "192.0.2.1", "192.0.2.1"),
            ("AAAA", "2001:db8::1", "2001:db8::1"),
            ("MX", "10 mail.example.com.", "10 mail.example.com"),
            ("MX", "0 .", "no mail server: it takes no mail"),
            ("NS", "ns1.example.com.", "ns1.example.com"),
            ("TXT", '"v=spf1 " "-all"', "v=spf1 -all"),
            ("CAA", '0 issue "ca.test"', "issue ca.test"),
            (
                "SOA",
                "ns1.example.com. admin.example.com. 1 2 3 4 5",
                "primary ns1.example.com, contact admin@example.com",
            ),
        ],
    )
    async def test_describes_each_type_of_record(
        self,
        make_network: NetworkFactory,
        type_: str,
        record: str,
        expected: str,
    ) -> None:
        # Arrange
        line = f"example.com {type_} {record}"
        network = make_network(FakeServer({f"example.com {type_}": [line]}))

        # Act
        items = await dns.function(network, SETTINGS, ["example.com"], [type_])

        # Assert
        assert [(item.type, item.value) for item in items] == [
            (type_.lower(), expected),
        ]

    async def test_keeps_the_cname_of_an_alias_once(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        alias = "www.example.com CNAME example.com."
        server = FakeServer(
            {
                "www.example.com A": [alias, "example.com A 192.0.2.1"],
                "www.example.com AAAA": [alias],
            },
        )
        network = make_network(server)

        # Act
        items = await dns.function(
            network,
            SETTINGS,
            ["www.example.com"],
            ["A", "AAAA"],
        )

        # Assert
        assert [(item.name, item.type, item.value) for item in items] == [
            ("www.example.com", "cname", "example.com"),
            ("www.example.com", "a", "192.0.2.1"),
        ]

    async def test_says_that_a_name_does_not_exist(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeServer({}, status=rcode.NXDOMAIN))

        # Act
        items = await dns.function(network, SETTINGS, ["no.example.com"], ["A"])

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("status", "does not exist"),
        ]

    async def test_reads_the_policy_of_dmarc_in_the_name_of_the_domain(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        policy = '_dmarc.example.com TXT "v=DMARC1; p=reject"'
        network = make_network(FakeServer({"_dmarc.example.com TXT": [policy]}))

        # Act
        items = await dns.function(
            network,
            SETTINGS,
            ["example.com"],
            ["DMARC"],
        )

        # Assert
        assert [(item.name, item.type, item.value) for item in items] == [
            ("example.com", "dmarc", "v=DMARC1; p=reject"),
        ]

    async def test_a_domain_without_dmarc_still_exists(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        network = make_network(FakeServer({}, status=rcode.NXDOMAIN))

        # Act
        items = await dns.function(
            network,
            SETTINGS,
            ["example.com"],
            ["DMARC"],
        )

        # Assert
        assert [(item.type, item.value) for item in items] == [
            ("dmarc", "no DMARC policy"),
        ]

    async def test_a_failed_lookup_keeps_the_results_of_the_others(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        records = {"example.com A": ["example.com A 192.0.2.1"]}
        network = make_network(FakeServer(records, status=rcode.SERVFAIL))

        # Act
        with pytest.raises(ToolError) as raised:
            await dns.function(
                network,
                SETTINGS,
                ["example.com", "bad.example.com"],
                ["A"],
            )

        # Assert
        assert str(raised.value) == "A of bad.example.com: DNS status SERVFAIL"
        assert [item.value for item in raised.value.results] == ["192.0.2.1"]

    async def test_says_why_the_server_did_not_answer(
        self,
        make_network: NetworkFactory,
    ) -> None:
        # Arrange
        def fail(request: httpx2.Request) -> httpx2.Response:
            raise httpx2.ConnectError("no route")

        network = make_network(fail)

        # Act
        with pytest.raises(ToolError) as raised:
            await dns.function(network, SETTINGS, ["example.com"], ["A"])

        # Assert
        assert str(raised.value) == "A of example.com: no route"
