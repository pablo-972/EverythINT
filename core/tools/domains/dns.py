import asyncio
from typing import Annotated, Literal

import httpx
from pydantic import BaseModel, Field

from core.exceptions import ToolError
from core.tools.domains.names import Domain
from core.tools.tool import Item, tool
from core.utils.logger import get_logger


logger = get_logger(__name__)

# Over HTTPS, so that it can go through Tor.
URL = "https://cloudflare-dns.com/dns-query"
TIMEOUT_SECONDS = 15.0

RecordType = Literal["A", "AAAA", "MX", "NS", "TXT"]

# CNAME comes with the others when the name is an alias.
TYPE_NAMES = {1: "a", 2: "ns", 5: "cname", 15: "mx", 16: "txt", 28: "aaaa"}

STATUS_OK = 0
STATUS_NO_SUCH_NAME = 3


class Record(BaseModel):
    type: int
    data: str


class DnsAnswer(BaseModel):
    status: int = Field(alias="Status")
    records: list[Record] = Field(alias="Answer", default=[])


@tool
async def dns(
    domains: Annotated[list[Domain], Field(min_length=1, max_length=20)],
    types: Annotated[list[RecordType], Field(min_length=1)],
) -> list[Item]:
    """Looks up DNS records: IP addresses, mail servers, services.

    Args:
        domains: Full names to look up: the domain or its subdomains. The name
            of a subdomain tells what it is for, such as mail, vpn, dev or
            test.
        types: Records to ask for. A: IPv4 addresses. AAAA: IPv6 addresses.
            MX: mail servers. NS: DNS servers. TXT: texts that show the
            services it uses, such as SPF or verifications.
    """
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        lookups = await asyncio.gather(
            *(
                _look_up(client, domain, record_type)
                for domain in dict.fromkeys(domains)
                for record_type in dict.fromkeys(types)
            ),
        )

    items = [item for found, _ in lookups for item in found]
    errors = [error for _, error in lookups if error]
    if errors and not items:
        raise ToolError("; ".join(errors))

    if errors:
        logger.warning("dns: %s", "; ".join(errors))

    # The CNAME comes once per type.
    return list(dict.fromkeys(items))


async def _look_up(
    client: httpx.AsyncClient,
    domain: str,
    record_type: str,
) -> tuple[list[Item], str | None]:
    """The records, or why there are none. One failure does not stop the
    others."""
    try:
        response = await client.get(
            URL,
            params={"name": domain, "type": record_type},
            headers={"Accept": "application/dns-json"},
        )
        response.raise_for_status()
        answer = DnsAnswer.model_validate_json(response.content)
    except (httpx.HTTPError, ValueError) as exc:
        return [], f"{record_type} of {domain}: {exc or type(exc).__name__}"

    if answer.status not in (STATUS_OK, STATUS_NO_SUCH_NAME):
        return [], f"{record_type} of {domain}: DNS status {answer.status}"

    items = [
        Item(name=domain, type=TYPE_NAMES[record.type], value=record.data)
        for record in answer.records
        if record.type in TYPE_NAMES
    ]
    return items, None

