import re
from typing import Annotated

from pydantic import AfterValidator


# Types of the results of the domain tools.
SUBDOMAIN = "subdomain"
RELATED_DOMAIN = "related_domain"
STATUS = "status"

# The last part needs a letter, so that an IP address is not a domain.
DOMAIN = re.compile(r"[a-z0-9_-]+(\.[a-z0-9_-]+)*\.[a-z0-9-]*[a-z][a-z0-9-]*")


def is_domain(text: str) -> bool:
    return DOMAIN.fullmatch(text) is not None


def is_in_domain(name: str, domain: str) -> bool:
    return is_domain(name) and (name == domain or name.endswith(f".{domain}"))


def clean_domain(text: str) -> str:
    domain = text.strip().lower()
    if not is_domain(domain):
        raise ValueError(f"not a domain: {text}")

    return domain


Domain = Annotated[str, AfterValidator(clean_domain)]
