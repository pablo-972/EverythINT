import ipaddress
from enum import StrEnum
from typing import Annotated

from pydantic import AfterValidator


def clean_ip(text: str) -> str:
    """As the registries take it: 2001:DB8::1 as 2001:db8::1. Only public
    addresses: private and reserved ones have no holder to look up."""
    try:
        address = ipaddress.ip_address(text.strip())
    except ValueError as exc:
        raise ValueError(f"not an IP address: {text}") from exc
    if not address.is_global:
        raise ValueError(f"not a public IP address: {text}")

    return str(address)


IpAddress = Annotated[str, AfterValidator(clean_ip)]


class IpResult(StrEnum):
    """The kinds of results the IP tools return, as the type of each Item.
    The reports show these values, so changing one changes their output."""

    RANGE = "range"
    """The block the address is in, such as 192.0.2.0/24."""

    NETWORK = "network"
    """The name the registry gives the block."""

    HOLDER = "holder"
    ADDRESS = "address"
    """The postal address of the holder."""

    PHONE = "phone"
    EMAIL = "email"
    CONTACT = "contact"
    """Someone else in the registration, in one line:
    technical: Jane Doe · +1.5555550100 · jane@example.com."""

    COUNTRY = "country"
    REGISTERED = "registered"

    HOSTNAME = "hostname"
    """The name of the address in DNS, such as mail.example.com."""
