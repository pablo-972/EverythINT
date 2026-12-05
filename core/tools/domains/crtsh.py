import asyncio

import httpx
from pydantic import BaseModel, TypeAdapter

from config.sections.tools import CrtshSettings
from core.exceptions import ToolError
from core.tools.base.result import Item
from core.tools.domains.names import Domain, is_in_domain
from core.tools.tool import tool


# When it is overloaded it also answers 404 for domains it has.
TEMPORARY_CODES = (404, 429)


class Certificate(BaseModel):
    name_value: str
    """Several names, one per line."""


CERTIFICATES = TypeAdapter(list[Certificate])


@tool
async def crtsh(
    client: httpx.AsyncClient,
    settings: CrtshSettings,
    domain: Domain,
) -> list[Item]:
    """Finds the subdomains of a domain, such as www or mail. Slow.

    Args:
        domain: The domain, such as example.com.
    """
    try:
        async with asyncio.timeout(settings.max_seconds):
            certificates = await _download(client, settings, domain)
    except TimeoutError as exc:
        message = f"no answer in {settings.max_seconds:g} seconds"
        raise ToolError(message) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise ToolError(str(exc) or type(exc).__name__) from exc

    return [
        Item(name=domain, type="subdomain", value=name)
        for name in _find_subdomains(certificates, domain)
    ]


async def _download(
    client: httpx.AsyncClient,
    settings: CrtshSettings,
    domain: str,
) -> list[Certificate]:
    params = {"q": domain, "output": "json"}
    attempt = 1
    while True:
        try:
            response = await client.get(
                settings.url,
                params=params,
                timeout=settings.timeout_seconds,
            )
            response.raise_for_status()
            return CERTIFICATES.validate_json(response.content)
        except (httpx.HTTPError, ValueError) as exc:
            if attempt == settings.tries or not _is_temporary(exc):
                raise

        attempt += 1
        await asyncio.sleep(settings.wait_seconds)


def _is_temporary(exc: Exception) -> bool:
    """Whether trying again may work: no answer, an overloaded server or an
    error page instead of JSON."""
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code >= 500 or code in TEMPORARY_CODES

    return True


def _find_subdomains(certificates: list[Certificate], domain: str) -> list[str]:
    names = set()
    for certificate in certificates:
        for line in certificate.name_value.splitlines():
            name = line.lower().removeprefix("*.")
            # There are also emails and names of other domains.
            if is_in_domain(name, domain) and name != domain:
                names.add(name)

    return sorted(names)
