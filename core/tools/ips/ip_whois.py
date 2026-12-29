import asyncio
import ipaddress
import json
from typing import Any

import httpx2
import whodap
from whodap.errors import NotFoundError, WhodapError

from config.sections.tools import IpWhoisSettings
from core.exceptions import ToolError
from core.tools.contract.models import Item
from core.tools.contract.tool import tool
from core.tools.gateways.network import Network, describe_failure
from core.tools.ips.address import IpAddress, IpResult
from core.utils.lists import unique


@tool
async def ip_whois(
    network: Network,
    settings: IpWhoisSettings,
    ip: IpAddress,
) -> list[Item]:
    """Finds who holds an IP address: the organization, its country, the
    block it is in, the name of that block and when it was registered. It
    does not find its hostname.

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

    for holder in _read_holders(answer.get("entities", [])):
        items.append(Item(name=ip, type=IpResult.HOLDER, value=holder))

    country = answer.get("country")
    if country:
        value = str(country).upper()
        items.append(Item(name=ip, type=IpResult.COUNTRY, value=value))

    registered = _read_registered(answer)
    if registered:
        result = IpResult.REGISTERED
        items.append(Item(name=ip, type=result, value=registered))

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


def _read_holders(entities: list[Any]) -> list[str]:
    """The organizations that registered it, at any level: RIPE puts them
    under its maintainer. Never the names of people."""
    holders = []
    for entity in entities:
        is_registrant = "registrant" in entity.get("roles", [])
        if is_registrant and _read_card(entity, "kind") == "org":
            name = _read_card(entity, "fn")
            if name:
                holders.append(name)

        holders.extend(_read_holders(entity.get("entities", [])))

    return holders


def _read_card(entity: dict[str, Any], key: str) -> str | None:
    """A field of its jCard: ["vcard", [["fn", {}, "text", "Google LLC"]]]."""
    card = entity.get("vcardArray")
    if not card or len(card) < 2:
        return None

    for field in card[1]:
        if len(field) >= 4 and field[0] == key:
            return str(field[3])

    return None


def _read_registered(answer: dict[str, Any]) -> str | None:
    """Its day: the time is the one of the registry."""
    for event in answer.get("events", []):
        date = event.get("eventDate")
        if event.get("eventAction") == "registration" and date:
            return str(date)[:10]

    return None
