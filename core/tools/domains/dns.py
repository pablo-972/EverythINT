import asyncio
import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from config.sections.tools import DnsSettings
from core.exceptions import NetworkError, ToolError
from core.tools.domains.domain import Domain, DomainResult
from core.tools.network import Network
from core.tools.tool import Item, tool


# DMARC is not a type of DNS: it is the TXT of _dmarc.<domain>.
RecordType = Literal["A", "AAAA", "MX", "NS", "TXT", "SOA", "CAA", "DMARC"]


# The status of an answer.
RCODE_OK = 0
RCODE_NXDOMAIN = 3

# Of the TXT in the answers, where DMARC comes.
TXT_NUMBER = 16

# The number of each type in the answers. CNAME is not asked for: it comes with
# the others when the name is an alias.
RESULTS_BY_TYPE = {
    1: DomainResult.A,
    2: DomainResult.NS,
    5: DomainResult.CNAME,
    6: DomainResult.SOA,
    15: DomainResult.MX,
    TXT_NUMBER: DomainResult.TXT,
    28: DomainResult.AAAA,
    257: DomainResult.CAA,
}

# A long TXT comes in several quoted pieces.
QUOTED_TEXT = re.compile(r'"((?:[^"\\]|\\.)*)"')


class Record(BaseModel):
    type: int
    data: str


class DnsAnswer(BaseModel):
    """The JSON answer of DNS over HTTPS, as Cloudflare and Google give it."""
    status: int = Field(alias="Status")
    records: list[Record] = Field(alias="Answer", default=[])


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
    try:
        async with limit:
            response = await network.get(
                settings.url,
                params={"name": name, "type": query_type},
                headers={"Accept": "application/dns-json"},
                timeout_seconds=settings.timeout_seconds,
            )
        answer = DnsAnswer.model_validate_json(response.content)
    except NetworkError as exc:
        return [], f"{label}: {exc}"
    except ValueError:
        return [], f"{label}: the answer is not the expected JSON"

    if answer.status not in (RCODE_OK, RCODE_NXDOMAIN):
        return [], f"{label}: DNS status {answer.status}"

    if record_type == "DMARC":
        return _read_dmarc(domain, answer), None

    if answer.status == RCODE_NXDOMAIN:
        status = DomainResult.STATUS
        return [Item(name=domain, type=status, value="does not exist")], None

    items = []
    for record in answer.records:
        if record.type not in RESULTS_BY_TYPE:
            continue

        result = RESULTS_BY_TYPE[record.type]
        value = _clean_value(result, record.data)
        items.append(Item(name=domain, type=result, value=value))

    return items, None


def _build_query(domain: str, record_type: RecordType) -> tuple[str, str]:
    """The name and the type asked to the server."""
    if record_type == "DMARC":
        return f"_dmarc.{domain}", "TXT"

    return domain, record_type


def _read_dmarc(domain: str, answer: DnsAnswer) -> list[Item]:
    """The policy, in the name of the domain, or that it has none: a _dmarc
    that does not exist is not a domain that does not exist."""
    items = []
    for record in answer.records:
        # A CNAME on the way is not kept.
        if record.type != TXT_NUMBER:
            continue
        value = _clean_value(DomainResult.DMARC, record.data)
        items.append(Item(name=domain, type=DomainResult.DMARC, value=value))

    if not items:
        no_policy = "no DMARC policy"
        return [Item(name=domain, type=DomainResult.DMARC, value=no_policy)]

    return items


def _clean_value(result: DomainResult, data: str) -> str:
    """The value as a model reads it best: TXT without quotes, names without
    the last dot, and an MX that takes no mail said in words."""
    match result:
        case DomainResult.TXT | DomainResult.DMARC:
            pieces = QUOTED_TEXT.findall(data)
            if not pieces:
                return data
            return "".join(pieces)
        case DomainResult.MX:
            priority, _, server = data.partition(" ")
            # A lone dot means that the domain takes no mail.
            if server in (".", ""):
                return "no mail server: it takes no mail"
            return f"{priority} {server.removesuffix('.')}"
        case DomainResult.CNAME | DomainResult.NS:
            return data.removesuffix(".")
        case DomainResult.SOA:
            return _clean_soa(data)
        case DomainResult.CAA:
            return _clean_caa(data)
        case _:
            return data


def _clean_soa(data: str) -> str:
    """ns1.example.com. admin.example.com. 2024 900... as the server and the
    email of its contact, whose first dot is the @."""
    parts = data.split()
    if len(parts) < 2:
        return data

    server = parts[0].removesuffix(".")
    contact = parts[1].removesuffix(".").replace(".", "@", 1)
    return f"primary {server}, contact {contact}"


def _clean_caa(data: str) -> str:
    """0 issue "pki.goog" without its flags nor quotes: issue pki.goog."""
    parts = data.split(" ", 2)
    if len(parts) < 3:
        return data

    tag = parts[1]
    value = parts[2].strip('"')
    return f"{tag} {value}"


def _unique[T](values: list[T]) -> list[T]:
    """Without repeated values, in their order."""
    unique: list[T] = []
    for value in values:
        if value not in unique:
            unique.append(value)

    return unique
