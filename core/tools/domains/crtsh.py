import asyncio

from pydantic import BaseModel, TypeAdapter

from config.sections.tools import CrtshSettings
from core.exceptions import NetworkError, ToolError
from core.tools.contract.models import Item
from core.tools.contract.tool import tool
from core.tools.domains.domain import (
    Domain,
    DomainResult,
    is_domain,
    is_in_domain,
)
from core.tools.gateways.network import Network


# When it is overloaded it also answers 404 for domains it has.
TEMPORARY_CODES = (404, 429)


class Certificate(BaseModel):
    """An entry of the JSON of crt.sh: only the names of a certificate."""

    name_value: str
    """Several names, one per line."""


CERTIFICATES = TypeAdapter(list[Certificate])


@tool
async def crtsh(
    network: Network,
    settings: CrtshSettings,
    domain: Domain,
) -> list[Item]:
    """Finds the subdomains of a domain, such as www or mail, and other
    domains in its certificates, which often belong to the same owner. It
    is slow, and not needed for a name that is already known: dns looks it
    up directly.

    Args:
        domain: The domain, such as example.com.
    """
    try:
        async with asyncio.timeout(settings.max_seconds):
            certificates = await _download(network, settings, domain)
    except TimeoutError as exc:
        message = f"no answer in {settings.max_seconds:g} seconds"
        raise ToolError(message) from exc
    except ValueError as exc:
        raise ToolError("the answer is not the expected JSON") from exc

    subdomains, related = _find_names(
        certificates,
        domain,
        max_related=settings.max_related_names,
    )
    items = _to_items(domain, DomainResult.SUBDOMAIN, subdomains)
    items += _to_items(domain, DomainResult.RELATED_DOMAIN, related)
    return items


async def _download(
    network: Network,
    settings: CrtshSettings,
    domain: str,
) -> list[Certificate]:
    params = {"q": domain, "output": "json"}
    attempt = 1
    while True:
        try:
            response = await network.get(
                settings.url,
                params=params,
                timeout_seconds=settings.timeout_seconds,
            )
            return CERTIFICATES.validate_json(response.content)
        except (NetworkError, ValueError) as exc:
            if attempt == settings.tries or not _is_temporary(exc):
                raise

        attempt += 1
        await asyncio.sleep(settings.wait_seconds)


def _is_temporary(exc: Exception) -> bool:
    """Whether trying again may work: no answer, an overloaded server or an
    error page instead of JSON."""
    if isinstance(exc, NetworkError) and exc.status_code is not None:
        code = exc.status_code
        return code >= 500 or code in TEMPORARY_CODES

    return True


def _find_names(
    certificates: list[Certificate],
    domain: str,
    *,
    max_related: int,
) -> tuple[list[str], list[str]]:
    """The subdomains, and the names of other domains in the same
    certificates, unless a certificate is shared by too many domains."""
    subdomains: set[str] = set()
    related: set[str] = set()
    for certificate in certificates:
        others: set[str] = set()
        for name in _read_names(certificate):
            if not is_in_domain(name, domain):
                others.add(name)
            elif name != domain:
                subdomains.add(name)

        # Big providers put hundreds of their clients in one certificate.
        if _count_domains(others) <= max_related:
            related.update(others)

    return sorted(subdomains), sorted(related)


def _read_names(certificate: Certificate) -> set[str]:
    """Its domains: without the * of wildcards, and without the emails and
    free text that some certificates hold."""
    names = set()
    for line in certificate.name_value.splitlines():
        name = line.strip().lower().removeprefix("*.")
        if is_domain(name):
            names.add(name)

    return names


def _count_domains(names: set[str]) -> int:
    """How many registered domains the names belong to."""
    domains = set()
    for name in names:
        domains.add(_registered_domain(name))

    return len(domains)


def _registered_domain(name: str) -> str:
    """Its last two parts: example.net for a.example.net. With suffixes such
    as co.uk it counts more domains, which only makes it stricter."""
    return ".".join(name.split(".")[-2:])


def _to_items(domain: str, type_: DomainResult, names: list[str]) -> list[Item]:
    return [Item(name=domain, type=type_, value=name) for name in names]
