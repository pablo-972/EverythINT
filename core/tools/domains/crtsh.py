import asyncio

import httpx
from pydantic import BaseModel, TypeAdapter

from core.tools.domains.names import Domain, is_in_domain
from core.tools.tool import Item, Tool, ToolParams, ToolResult


NAME = "crtsh"
URL = "https://crt.sh/"
TIMEOUT_SECONDS = 60.0
TRIES = 5
WAIT_SECONDS = 5.0


class CrtshParams(ToolParams):
    domain: Domain

    def is_inside(self, target: str) -> bool:
        return is_in_domain(self.domain, target)


class Certificate(BaseModel):
    name_value: str
    """Several names, one per line."""


CERTIFICATES = TypeAdapter(list[Certificate])


async def run(params: CrtshParams) -> ToolResult:
    try:
        certificates = await _download(params.domain)
    except (httpx.HTTPError, ValueError) as exc:
        return ToolResult(
            tool=NAME,
            params=params.model_dump(),
            error=str(exc) or type(exc).__name__,
        )

    return ToolResult(
        tool=NAME,
        params=params.model_dump(),
        results=[
            Item(name=params.domain, type="subdomain", value=name)
            for name in _find_subdomains(certificates, params.domain)
        ],
    )


async def _download(domain: str) -> list[Certificate]:
    params = {"q": domain, "output": "json"}
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        attempt = 1
        while True:
            try:
                response = await client.get(URL, params=params)
                response.raise_for_status()
                return CERTIFICATES.validate_json(response.content)
            except (httpx.HTTPError, ValueError):
                if attempt == TRIES:
                    raise

            attempt += 1
            await asyncio.sleep(WAIT_SECONDS)


def _find_subdomains(certificates: list[Certificate], domain: str) -> list[str]:
    names = set()
    for certificate in certificates:
        for line in certificate.name_value.splitlines():
            name = line.lower().removeprefix("*.")
            # There are also emails and names of other domains.
            if is_in_domain(name, domain) and name != domain:
                names.add(name)

    return sorted(names)


TOOL = Tool(name=NAME, params=CrtshParams, run=run)
