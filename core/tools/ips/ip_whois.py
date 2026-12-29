import asyncio
import ipaddress
import json
from typing import Any

import httpx2
import whodap
from whodap.errors import NotFoundError, WhodapError

from config.sections.tools import IpWhoisSettings
from core.exceptions import ToolError
from core.models.results import Item
from core.tools.gateways.network import Network, describe_failure
from core.tools.ips.address import IpAddress, IpResult
from core.tools.tool import tool
from core.utils.lists import unique


@tool
async def ip_whois(
    network: Network,
    settings: IpWhoisSettings,
    ip: IpAddress,
) -> list[Item]:
    """Finds who holds an IP address: the organization, with its address,
    phone and email, the people and teams to contact, such as the one for
    abuse, its country, the block it is in, the name of that block and when
    it was registered. It does not find its hostname.

    Args:
        ip: The public IP address, IPv4 or IPv6, such as 1.1.1.1.
    """
    try:
        async with asyncio.timeout(settings.max_seconds):
            answer = await _look_up(network, ip)
    except TimeoutError as exc:
        message = f"no answer in {settings.max_seconds:g} seconds"
        raise ToolError(message) from exc
    except NotFoundError:
        return []
    # whodap asserts that the registry answered JSON.
    except (json.JSONDecodeError, AssertionError) as exc:
        raise ToolError("the answer is not the expected JSON") from exc
    except httpx2.HTTPError as exc:
        raise ToolError(describe_failure(exc)) from exc
    except (WhodapError, OSError) as exc:
        raise ToolError(str(exc)) from exc

    return _to_items(ip, answer)


async def _look_up(network: Network, ip: str) -> dict[str, Any]:
    """RDAP, from the registry of its block (ARIN, RIPE...), which the list
    of IANA gives."""
    if ipaddress.ip_address(ip).version == 4:
        client = await whodap.IPv4Client.new_aio_client(
            httpx_client=network.client,
        )
    else:
        client = await whodap.IPv6Client.new_aio_client(
            httpx_client=network.client,
        )

    response = await client.aio_lookup(ip)
    answer: dict[str, Any] = json.loads(response.to_json())
    return answer


def _to_items(ip: str, answer: dict[str, Any]) -> list[Item]:
    items = []
    span = f"{answer.get('startAddress')} - {answer.get('endAddress')}"
    for block in _read_ranges(answer, span):
        items.append(Item(name=ip, type=IpResult.RANGE, value=block))

    # LACNIC names a block by its first and last address.
    network_name = answer.get("name")
    if network_name and network_name != span:
        value = str(network_name)
        items.append(Item(name=ip, type=IpResult.NETWORK, value=value))

    entities = _list_entities(answer.get("entities", []))
    for entity in entities:
        if _is_holder(entity):
            items += _describe_holder(ip, entity)

    country = answer.get("country")
    if country:
        value = str(country).upper()
        items.append(Item(name=ip, type=IpResult.COUNTRY, value=value))

    registered = _read_registered(answer)
    if registered:
        result = IpResult.REGISTERED
        items.append(Item(name=ip, type=result, value=registered))

    # The last ones: there can be many.
    for entity in entities:
        contact = _describe_contact(entity)
        if contact and not _is_holder(entity):
            items.append(Item(name=ip, type=IpResult.CONTACT, value=contact))

    return unique(items)


def _read_ranges(answer: dict[str, Any], span: str) -> list[str]:
    """As 192.0.2.0/24, or as the span from its first to its last address
    when the registry does not give it so."""
    ranges = []
    for block in answer.get("cidr0_cidrs", []):
        prefix = block.get("v4prefix")
        if prefix is None:
            prefix = block.get("v6prefix")
        if prefix:
            ranges.append(f"{prefix}/{block.get('length')}")

    if not ranges and answer.get("startAddress"):
        ranges.append(span)

    return ranges


def _list_entities(entities: list[Any]) -> list[dict[str, Any]]:
    """Everyone in the registration, at any level: RIPE puts the holder
    under its maintainer."""
    listed = []
    for entity in entities:
        listed.append(entity)
        listed += _list_entities(entity.get("entities", []))

    return listed


def _is_holder(entity: dict[str, Any]) -> bool:
    """Only an organization: RIPE gives its maintainers as people who
    registered the block."""
    is_registrant = "registrant" in entity.get("roles", [])
    return is_registrant and _read_texts(entity, "kind") == ["org"]


def _describe_holder(ip: str, entity: dict[str, Any]) -> list[Item]:
    values_by_type = {
        IpResult.HOLDER: _read_texts(entity, "fn"),
        IpResult.ADDRESS: _read_addresses(entity),
        IpResult.PHONE: _read_phones(entity),
        IpResult.EMAIL: _read_texts(entity, "email"),
    }
    items = []
    for type_, values in values_by_type.items():
        for value in values:
            items.append(Item(name=ip, type=type_, value=value))

    return items


def _describe_contact(entity: dict[str, Any]) -> str | None:
    """In one line, so that each phone and email stays with its name. None
    if the registry only gives its handle."""
    details = _read_texts(entity, "fn")
    details += _read_phones(entity)
    details += _read_texts(entity, "email")
    details += _read_addresses(entity)
    if not details:
        return None

    # Not with commas: an address has its own.
    roles = "/".join(entity.get("roles", []))
    return f"{roles or 'contact'}: {' · '.join(details)}"


def _read_texts(entity: dict[str, Any], key: str) -> list[str]:
    """The values of a field, such as its emails, each once."""
    values = [str(field[3]).strip() for field in _read_fields(entity, key)]
    return unique(value for value in values if value)


def _read_phones(entity: dict[str, Any]) -> list[str]:
    """Without its faxes."""
    phones = []
    for field in _read_fields(entity, "tel"):
        # One kind, or a list of them.
        if "fax" in field[1].get("type", ""):
            continue

        phone = str(field[3]).removeprefix("tel:").strip()
        if phone:
            phones.append(phone)

    return unique(phones)


def _read_addresses(entity: dict[str, Any]) -> list[str]:
    """Each in one line. The registries write it in the label, with several
    lines, or else in its parts."""
    addresses = []
    for field in _read_fields(entity, "adr"):
        lines = str(field[1].get("label", "")).splitlines()
        if not lines:
            lines = _list_parts(field[3])

        address = ", ".join(line.strip() for line in lines if line.strip())
        if address:
            addresses.append(address)

    return unique(addresses)


def _list_parts(value: Any) -> list[str]:
    """The parts of an address: a street of several lines is a list in the
    list."""
    if not isinstance(value, list):
        return [str(value)]

    parts = []
    for part in value:
        parts += _list_parts(part)

    return parts


def _read_fields(entity: dict[str, Any], key: str) -> list[list[Any]]:
    """The fields of its jCard with that name:
    ["vcard", [["fn", {}, "text", "Google LLC"]]]."""
    card = entity.get("vcardArray")
    if not card or len(card) < 2:
        return []

    return [field for field in card[1] if len(field) >= 4 and field[0] == key]


def _read_registered(answer: dict[str, Any]) -> str | None:
    """Its day: the time is the one of the registry."""
    for event in answer.get("events", []):
        date = event.get("eventDate")
        if event.get("eventAction") == "registration" and date:
            return str(date)[:10]

    return None
