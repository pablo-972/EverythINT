import asyncio
import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from config.sections.tools import DnsSettings
from core.exceptions import NetworkError, ToolError
from core.tools.domains.domain import Domain, DomainResult
from core.tools.network import Network
from core.tools.tool import Item, tool


RecordType = Literal["A", "AAAA", "MX", "NS", "TXT"]


# The status of an answer.
RCODE_OK = 0
RCODE_NXDOMAIN = 3

# The number of each type in the answers. CNAME is not asked for: it comes with
# the others when the name is an alias.
RESULTS_BY_TYPE = {
    1: DomainResult.A,
    2: DomainResult.NS,
    5: DomainResult.CNAME,
    15: DomainResult.MX,
    16: DomainResult.TXT,
    28: DomainResult.AAAA,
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
    """Looks up DNS records: IP addresses, mail servers, services.

    Args:
        domains: Full names to look up: the domain, its subdomains or names
            found in the results. The name of a subdomain tells what it is
            for, such as mail, vpn, dev or test.
        types: Records to ask for. A: IPv4 addresses. AAAA: IPv6 addresses.
            MX: mail servers. NS: DNS servers. TXT: texts that show the
            services it uses, such as SPF or verifications.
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
    try:
        async with limit:
            response = await network.get(
                settings.url,
                params={"name": domain, "type": record_type},
                headers={"Accept": "application/dns-json"},
                timeout_seconds=settings.timeout_seconds,
            )
        answer = DnsAnswer.model_validate_json(response.content)
    except NetworkError as exc:
        return [], f"{label}: {exc}"
    except ValueError:
        return [], f"{label}: the answer is not the expected JSON"

    if answer.status == RCODE_NXDOMAIN:
        status = DomainResult.STATUS
        return [Item(name=domain, type=status, value="does not exist")], None

    if answer.status != RCODE_OK:
        return [], f"{label}: DNS status {answer.status}"

    items = []
    for record in answer.records:
        if record.type not in RESULTS_BY_TYPE:
            continue

        result = RESULTS_BY_TYPE[record.type]
        value = _clean_value(result, record.data)
        items.append(Item(name=domain, type=result, value=value))

    return items, None


def _clean_value(result: DomainResult, data: str) -> str:
    """The value as a model reads it best: TXT without quotes, names without
    the last dot, and an MX that takes no mail said in words."""
    match result:
        case DomainResult.TXT:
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
        case _:
            return data


def _unique[T](values: list[T]) -> list[T]:
    """Without repeated values, in their order."""
    unique: list[T] = []
    for value in values:
        if value not in unique:
            unique.append(value)

    return unique
