import asyncio
from typing import Annotated, Literal

import httpx2

# The tool is named dns, like the package: only its modules are imported.
from dns import asyncquery, message, rcode, rdatatype
from dns.exception import DNSException
from dns.rdata import Rdata
from dns.rdtypes.ANY.CAA import CAA
from dns.rdtypes.ANY.CNAME import CNAME
from dns.rdtypes.ANY.MX import MX
from dns.rdtypes.ANY.NS import NS
from dns.rdtypes.ANY.SOA import SOA
from dns.rdtypes.ANY.TXT import TXT
from dns.rdtypes.IN.A import A
from dns.rdtypes.IN.AAAA import AAAA
from pydantic import Field

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.domains.domain import Domain, DomainResult
from core.tools.network import Network, describe_failure
from core.tools.tool import Item, tool


# DMARC is not a type of DNS: it is the TXT of _dmarc.<domain>.
RecordType = Literal["A", "AAAA", "MX", "NS", "TXT", "SOA", "CAA", "DMARC"]


# CNAME is not asked for: it comes with the others when the name is an alias.
RESULTS_BY_TYPE = {
    rdatatype.A: DomainResult.A,
    rdatatype.AAAA: DomainResult.AAAA,
    rdatatype.CNAME: DomainResult.CNAME,
    rdatatype.MX: DomainResult.MX,
    rdatatype.NS: DomainResult.NS,
    rdatatype.TXT: DomainResult.TXT,
    rdatatype.SOA: DomainResult.SOA,
    rdatatype.CAA: DomainResult.CAA,
}


@tool
async def dns(
    network: Network,
    settings: DnsSettings,
    domains: Annotated[list[Domain], Field(min_length=1)],
    types: Annotated[list[RecordType], Field(min_length=1)],
) -> list[Item]:
    """Looks up DNS records: IP addresses, mail servers, services, and how
    the domain guards its mail and its certificates.

    Args:
        domains: Full names to look up: the domain, its subdomains or names
            found in the results. The name of a subdomain tells what it is
            for, such as mail, vpn, dev or test.
        types: Records to ask for. A: IPv4 addresses. AAAA: IPv6 addresses.
            MX: mail servers. NS: DNS servers. TXT: texts that show the
            services it uses, such as SPF or verifications. SOA: the main
            DNS server and its contact. CAA: who may issue its
            certificates. DMARC: its policy against forged mail.
    """
    limit = asyncio.Semaphore(settings.max_concurrent)
    tasks = []
    async with asyncio.TaskGroup() as group:
        for domain in _unique(domains):
            for record_type in _unique(types):
                lookup = _look_up(network, settings, limit, domain, record_type)
                tasks.append(group.create_task(lookup))

    items: list[Item] = []
    errors: list[str] = []
    for task in tasks:
        found, error = task.result()
        items += found
        if error:
            errors.append(error)

    # The CNAME comes once per type.
    items = _unique(items)
    if errors:
        raise ToolError("; ".join(errors), items)

    return items


async def _look_up(
    network: Network,
    settings: DnsSettings,
    limit: asyncio.Semaphore,
    domain: str,
    record_type: RecordType,
) -> tuple[list[Item], str | None]:
    """The records found, or why they could not be looked up. A failure is
    returned, not raised, so that the other lookups go on."""
    label = f"{record_type} of {domain}"
    name, query_type = _build_query(domain, record_type)
    query = message.make_query(name, query_type)
    try:
        async with limit:
            answer = await asyncquery.https(
                query,
                settings.url,
                timeout=settings.timeout_seconds,
                client=network.client,
            )
    except DNSException as exc:
        return [], f"{label}: {exc}"
    except httpx2.HTTPError as exc:
        return [], f"{label}: {describe_failure(exc)}"
    except ValueError as exc:
        # An answer that is not 2xx, whose next lines are its whole body.
        return [], f"{label}: {str(exc).splitlines()[0]}"

    status = answer.rcode()
    if status not in (rcode.NOERROR, rcode.NXDOMAIN):
        return [], f"{label}: DNS status {rcode.to_text(status)}"

    if record_type == "DMARC":
        return _read_dmarc(domain, answer), None

    if status == rcode.NXDOMAIN:
        missing = Item(
            name=domain,
            type=DomainResult.STATUS,
            value="does not exist",
        )
        return [missing], None

    items = []
    for rrset in answer.answer:
        if rrset.rdtype not in RESULTS_BY_TYPE:
            continue

        result = RESULTS_BY_TYPE[rrset.rdtype]
        for record in rrset:
            value = _describe_record(record)
            items.append(Item(name=domain, type=result, value=value))

    return items, None


def _build_query(domain: str, record_type: RecordType) -> tuple[str, str]:
    """The name and the type asked to the server."""
    if record_type == "DMARC":
        return f"_dmarc.{domain}", "TXT"

    return domain, record_type


def _read_dmarc(domain: str, answer: message.Message) -> list[Item]:
    """The policy, in the name of the domain, or that it has none: a _dmarc
    that does not exist is not a domain that does not exist."""
    items = []
    for rrset in answer.answer:
        # A CNAME on the way is not kept.
        if rrset.rdtype != rdatatype.TXT:
            continue
        for record in rrset:
            value = _describe_record(record)
            item = Item(name=domain, type=DomainResult.DMARC, value=value)
            items.append(item)

    if not items:
        no_policy = "no DMARC policy"
        return [Item(name=domain, type=DomainResult.DMARC, value=no_policy)]

    return items


def _describe_record(record: Rdata) -> str:
    """The record as a model reads it best: names without the last dot, a
    TXT in one piece, and an MX that takes no mail said in words."""
    match record:
        case A() | AAAA():
            return str(record.address)
        case MX():
            server = record.exchange.to_text(omit_final_dot=True)
            # A lone dot means that the domain takes no mail.
            if server == ".":
                return "no mail server: it takes no mail"
            return f"{record.preference} {server}"
        case CNAME() | NS():
            return record.target.to_text(omit_final_dot=True)
        case TXT():
            return b"".join(record.strings).decode(errors="replace")
        case SOA():
            server = record.mname.to_text(omit_final_dot=True)
            # Its first dot is the @ of an email.
            mailbox = record.rname.to_text(omit_final_dot=True)
            contact = mailbox.replace(".", "@", 1)
            return f"primary {server}, contact {contact}"
        case CAA():
            tag = record.tag.decode(errors="replace")
            value = record.value.decode(errors="replace")
            return f"{tag} {value}"
        case _:
            return record.to_text()


def _unique[T](values: list[T]) -> list[T]:
    """Without repeated values, in their order."""
    unique: list[T] = []
    for value in values:
        if value not in unique:
            unique.append(value)

    return unique
