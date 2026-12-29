import asyncio
import json
import re
from datetime import datetime
from typing import Any

import asyncwhois
import httpx2
import whodap
from asyncwhois.errors import NotFoundError as WhoisNotFound
from asyncwhois.errors import WhoIsError
from tldextract import TLDExtract
from whodap.errors import NotFoundError as RdapNotFound
from whodap.errors import WhodapError

from config.sections.tools import WhoisSettings
from core.exceptions import ToolError
from core.models.results import Item
from core.tools.domains.domain import Domain, DomainResult
from core.tools.gateways.network import Network, describe_failure
from core.tools.tool import tool
from core.utils.lists import unique


# The list of suffixes it ships with: nothing downloaded, nothing written in
# the home folder.
SUFFIXES = TLDExtract(cache_dir=None, suffix_list_urls=())

# What is kept of the registration, by its key.
FIELDS = {
    "registrar": DomainResult.REGISTRAR,
    "registrant_organization": DomainResult.HOLDER,
    "registrant_name": DomainResult.HOLDER,
    "registrant_phone": DomainResult.PHONE,
    "registrant_email": DomainResult.EMAIL,
    "created": DomainResult.REGISTERED,
    "expires": DomainResult.EXPIRES,
}

# The address of the holder: whole in the first key with RDAP, and in pieces
# with whois.
ADDRESS_KEYS = (
    "registrant_address",
    "registrant_city",
    "registrant_state",
    "registrant_zipcode",
    "registrant_country",
)

# clientTransferProhibited, as whois writes it.
CAMEL_CASE = re.compile(r"(?<=[a-z])(?=[A-Z])")


@tool
async def whois(
    network: Network,
    settings: WhoisSettings,
    domain: Domain,
) -> list[Item]:
    """Finds who registered a domain: its holder, with its address, phone
    and email when they are public, its registrar, when it was registered
    and when it expires, its name servers and its status, such as a transfer
    lock.

    Args:
        domain: The domain, such as example.com. For a subdomain, the
            registration of its domain is found.
    """
    _check_registry(domain, settings.closed_registries)

    limit = asyncio.timeout(settings.max_seconds)
    try:
        async with limit:
            registration = await _look_up(network, settings, domain)
    except TimeoutError as exc:
        # Either the limit of the whole lookup, or the one of a request.
        seconds = settings.timeout_seconds
        if limit.expired():
            seconds = settings.max_seconds
        raise ToolError(f"no answer in {seconds:g} seconds") from exc
    except (RdapNotFound, WhoisNotFound):
        status = DomainResult.STATUS
        return [Item(name=domain, type=status, value="not registered")]
    # whodap asserts that the registry answered JSON.
    except (json.JSONDecodeError, AssertionError) as exc:
        raise ToolError("the answer is not the expected JSON") from exc
    except httpx2.HTTPError as exc:
        raise ToolError(describe_failure(exc)) from exc
    except (WhodapError, WhoIsError, OSError) as exc:
        raise ToolError(str(exc)) from exc

    return _to_items(domain, registration)


def _check_registry(domain: str, closed: list[str]) -> None:
    """Fail at once instead of waiting for a registry that does not
    answer."""
    suffix = domain.rpartition(".")[2]
    if suffix in closed:
        raise ToolError(
            f"the registry of .{suffix} only answers whois to authorized "
            "addresses: trying again does not help",
        )


async def _look_up(
    network: Network,
    settings: WhoisSettings,
    domain: str,
) -> dict[str, Any]:
    """RDAP, through the client of Network, or whois when the registry has
    no RDAP. Both give the same keys."""
    rdap = await whodap.DNSClient.new_aio_client(httpx_client=network.client)
    client = asyncwhois.DomainClient(
        whodap_client=rdap,
        tldextract_obj=SUFFIXES,
        proxy_url=network.proxy_url,
        timeout=int(settings.timeout_seconds),
    )
    try:
        _, registration = await client.aio_rdap(domain)
    except NotImplementedError:
        _, registration = await client.aio_whois(domain)

    return registration


def _to_items(domain: str, registration: dict[str, Any]) -> list[Item]:
    """In the name of the registered domain, which may not be the one asked
    for: example.com for www.example.com."""
    name = domain
    if registration.get("domain_name"):
        name = str(registration["domain_name"]).lower()

    items = []
    for key, result in FIELDS.items():
        value = registration.get(key)
        if not value:
            continue
        items.append(Item(name=name, type=result, value=_describe(value)))

    address = _read_address(registration)
    if address:
        items.append(Item(name=name, type=DomainResult.ADDRESS, value=address))

    for server in _read_list(registration, "name_servers"):
        value = str(server).lower()
        items.append(Item(name=name, type=DomainResult.NS, value=value))

    for status in _read_list(registration, "status"):
        value = CAMEL_CASE.sub(" ", str(status)).lower()
        status_type = DomainResult.REGISTRY_STATUS
        items.append(Item(name=name, type=status_type, value=value))

    return unique(items)


def _read_address(registration: dict[str, Any]) -> str:
    """In one line."""
    pieces = []
    for key in ADDRESS_KEYS:
        value = registration.get(key)
        if value:
            pieces.append(str(value).strip())

    return ", ".join(pieces)


def _read_list(registration: dict[str, Any], key: str) -> list[Any]:
    """Its values, or none: a registry without them leaves it empty or out."""
    values = registration.get(key)
    if not values:
        return []

    return list(values)


def _describe(value: Any) -> str:
    """A date as its day: its time is the one of the registry. A phone
    without the tel: of RDAP."""
    if isinstance(value, datetime):
        return value.date().isoformat()

    return str(value).removeprefix("tel:")
