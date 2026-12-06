import asyncio
import re
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field

from config.sections.tools import DnsSettings
from core.exceptions import ToolError
from core.tools.base.network import describe_error
from core.tools.base.result import Item
from core.tools.domains.names import STATUS, Domain
from core.tools.tool import tool


RecordType = Literal["A", "AAAA", "MX", "NS", "TXT"]


# Names the model may ask about in one call.
MAX_DOMAINS = 20

# The number of each type in the answers. CNAME is not asked for: it comes with
# the others when the name is an alias.
TYPE_NAMES = {
    1: "a",
    2: "ns",
    5: "cname",
    15: "mx",
    16: "txt",
    28: "aaaa",
}

# A long TXT comes in several quoted pieces.
QUOTED_TEXT = re.compile(r'"((?:[^"\\]|\\.)*)"')

RCODE_OK = 0
RCODE_NXDOMAIN = 3


class Record(BaseModel):
    type: int
    data: str


class DnsAnswer(BaseModel):
    status: int = Field(alias="Status")
    records: list[Record] = Field(alias="Answer", default=[])


@tool
async def dns(
    client: httpx.AsyncClient,
    settings: DnsSettings,
    domains: Annotated[
        list[Domain],
        Field(min_length=1, max_length=MAX_DOMAINS),
    ],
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
    lookups = []
    for domain in _unique(domains):
        for record_type in _unique(types):
            lookup = _look_up(client, settings, limit, domain, record_type)
            lookups.append(lookup)

    answers = await asyncio.gather(*lookups, return_exceptions=True)

    items: list[Item] = []
    errors: list[str] = []
    for answer in answers:
        if isinstance(answer, ToolError):
            errors.append(str(answer))
        elif isinstance(answer, BaseException):
            raise answer
        else:
            items += answer

    # The CNAME comes once per type.
    items = _unique(items)
    if errors:
        raise ToolError("; ".join(errors), items)

    return items


async def _look_up(
    client: httpx.AsyncClient,
    settings: DnsSettings,
    limit: asyncio.Semaphore,
    domain: str,
    record_type: str,
) -> list[Item]:
    try:
        async with limit:
            response = await client.get(
                settings.url,
                params={"name": domain, "type": record_type},
                headers={"Accept": "application/dns-json"},
                timeout=settings.timeout_seconds,
            )
        response.raise_for_status()
        answer = DnsAnswer.model_validate_json(response.content)
    except (httpx.HTTPError, ValueError) as exc:
        reason = describe_error(exc)
        raise ToolError(f"{record_type} of {domain}: {reason}") from exc

    if answer.status == RCODE_NXDOMAIN:
        return [Item(name=domain, type=STATUS, value="does not exist")]

    if answer.status != RCODE_OK:
        message = f"{record_type} of {domain}: DNS status {answer.status}"
        raise ToolError(message)

    items = []
    for record in answer.records:
        if record.type in TYPE_NAMES:
            type_name = TYPE_NAMES[record.type]
            items.append(_to_item(domain, type_name, record.data))

    return items


def _to_item(domain: str, type_name: str, data: str) -> Item:
    value = _clean_value(type_name, data)
    return Item(name=domain, type=type_name, value=value)


def _clean_value(record_type: str, data: str) -> str:
    """The value as a model reads it best: TXT without quotes, names without
    the last dot, and an MX that takes no mail said in words."""
    match record_type:
        case "txt":
            pieces = QUOTED_TEXT.findall(data)
            if not pieces:
                return data
            return "".join(pieces)
        case "mx":
            priority, _, server = data.partition(" ")
            # A lone dot means that the domain takes no mail.
            if server in (".", ""):
                return "no mail server: it takes no mail"
            return f"{priority} {server.removesuffix('.')}"
        case "cname" | "ns":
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
