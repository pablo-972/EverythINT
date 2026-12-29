import re
from enum import StrEnum
from typing import Annotated

import idna
from pydantic import AfterValidator


# The last part needs a letter, so that an IP address is not a domain.
DOMAIN = re.compile(r"[a-z0-9_-]+(\.[a-z0-9_-]+)*\.[a-z0-9-]*[a-z][a-z0-9-]*")


def is_domain(text: str) -> bool:
    return DOMAIN.fullmatch(text) is not None


def is_in_domain(name: str, domain: str) -> bool:
    return name == domain or name.endswith(f".{domain}")


def clean_domain(text: str) -> str:
    """As the services take it: in small letters, without the last dot, and
    españa.es as xn--espaa-rta.es."""
    domain = text.strip().lower().removesuffix(".")
    if not domain.isascii():
        domain = _encode(domain)
    if not is_domain(domain):
        raise ValueError(f"not a domain: {text}")

    return domain


def _encode(domain: str) -> str:
    try:
        return idna.encode(domain, uts46=True).decode()
    except idna.IDNAError as exc:
        raise ValueError(f"not a domain: {domain}") from exc


Domain = Annotated[str, AfterValidator(clean_domain)]


class DomainResult(StrEnum):
    """The kinds of results the domain tools return.

    Each value is the type of an Item, so it says what its value means: an
    IPv4 address for a, a mail server for mx. The reports show these values,
    so changing one changes their output.
    """

    SUBDOMAIN = "subdomain"
    RELATED_DOMAIN = "related_domain"
    A = "a"
    AAAA = "aaaa"
    CNAME = "cname"
    MX = "mx"
    NS = "ns"
    TXT = "txt"
    SOA = "soa"
    CAA = "caa"
    DMARC = "dmarc"
    REGISTRAR = "registrar"
    HOLDER = "holder"
    ADDRESS = "address"
    """The postal address of the holder."""

    PHONE = "phone"
    EMAIL = "email"
    REGISTERED = "registered"
    EXPIRES = "expires"
    REGISTRY_STATUS = "registry_status"
    """Locks and states of the registration, such as client transfer
    prohibited."""

    STATUS = "status"
    """The name does not exist."""
