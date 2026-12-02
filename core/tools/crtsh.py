import re
from datetime import UTC, datetime

import httpx
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from config.project import CRTSH_URL
from core.exceptions import ToolError
from core.tools.base import Tool
from core.tools.client import fetch


HOSTNAME = re.compile(
    r"(?=.{1,253}$)"
    r"(?:[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?\.)+"
    r"[a-z](?:[a-z0-9-]{0,61}[a-z0-9])",
)


class Subdomain(BaseModel):
    """A name under the domain, and when its first and last certificates
    were issued."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    first_seen: datetime
    last_seen: datetime


class _Certificate(BaseModel):
    """The part of a crt.sh entry we use. It may add others at any time."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    name_value: str
    """Names of the certificate, one per line."""

    not_before: datetime
    """In UTC, although crt.sh does not say it."""


_CERTIFICATES = TypeAdapter(list[_Certificate])


class CrtshTool(Tool):
    """crt.sh: the public record of certificates. Gives the subdomains of a
    domain without touching it."""

    async def search(self, query: str) -> list[Subdomain]:
        domain = query.strip().lower().removesuffix(".")
        if not HOSTNAME.fullmatch(domain):
            raise ToolError(f"not a domain: {query}")

        response = await fetch(
            self._client,
            CRTSH_URL,
            params={"q": domain, "output": "json"},
            timeout_seconds=self._settings.crtsh.timeout_seconds,
            retries=self._settings.crtsh.retries,
            # When overloaded it also says 404 for domains it does have.
            retry_codes=(httpx.codes.NOT_FOUND,),
        )

        return _find_subdomains(_parse(response.content), domain)


def _parse(content: bytes) -> list[_Certificate]:
    try:
        return _CERTIFICATES.validate_json(content)
    except ValidationError as exc:
        raise ToolError("crt.sh gave an answer that is not valid") from exc


def _find_subdomains(
    certificates: list[_Certificate],
    domain: str,
) -> list[Subdomain]:
    dates: dict[str, list[datetime]] = {}
    for certificate in certificates:
        issued = certificate.not_before.replace(tzinfo=UTC)
        for line in certificate.name_value.splitlines():
            name = line.strip().lower().removeprefix("*.")
            if _is_in_domain(name, domain):
                dates.setdefault(name, []).append(issued)

    return [
        Subdomain(name=name, first_seen=min(seen), last_seen=max(seen))
        for name, seen in sorted(dates.items())
    ]


def _is_in_domain(name: str, domain: str) -> bool:
    """Certificates also hold emails, free text and names of others."""
    if not HOSTNAME.fullmatch(name):
        return False

    return name == domain or name.endswith(f".{domain}")
