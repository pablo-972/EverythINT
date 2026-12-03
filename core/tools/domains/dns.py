import asyncio
from typing import Literal

import httpx
from pydantic import BaseModel, Field

from core.tools.domains.names import Domain, is_in_domain
from core.tools.tool import Item, Tool, ToolParams, ToolResult


NAME = "dns"
# Over HTTPS, so that it can go through Tor.
URL = "https://cloudflare-dns.com/dns-query"
TIMEOUT_SECONDS = 15.0
MAX_DOMAINS = 20

RecordType = Literal["A", "AAAA", "MX", "NS", "TXT"]

# CNAME comes with the others when the name is an alias.
TYPE_NAMES = {1: "a", 2: "ns", 5: "cname", 15: "mx", 16: "txt", 28: "aaaa"}

STATUS_OK = 0
STATUS_NO_SUCH_NAME = 3


class DnsParams(ToolParams):
    domains: list[Domain] = Field(min_length=1, max_length=MAX_DOMAINS)
    types: list[RecordType] = Field(min_length=1)

    def is_inside(self, target: str) -> bool:
        return all(is_in_domain(name, target) for name in self.domains)


class Record(BaseModel):
    type: int
    data: str


class DnsAnswer(BaseModel):
    status: int = Field(alias="Status")
    records: list[Record] = Field(alias="Answer", default=[])


async def run(params: DnsParams) -> ToolResult:
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        lookups = await asyncio.gather(
            *(
                _look_up(client, domain, record_type)
                for domain in dict.fromkeys(params.domains)
                for record_type in dict.fromkeys(params.types)
            ),
        )

    items = [item for found, _ in lookups for item in found]
    errors = [error for _, error in lookups if error]
    return ToolResult(
        tool=NAME,
        params=params.model_dump(),
        # The CNAME comes once per type.
        results=list(dict.fromkeys(items)),
        error="; ".join(errors) or None,
    )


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


TOOL = Tool(name=NAME, params=DnsParams, run=run)
