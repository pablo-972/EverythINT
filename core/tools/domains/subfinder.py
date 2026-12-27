from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    StringConstraints,
    ValidationError,
)

from config.sections.tools import SubfinderSettings
from core.exceptions import ToolError
from core.tools.contract.models import Item
from core.tools.contract.tool import tool
from core.tools.domains.domain import (
    Domain,
    DomainResult,
    is_domain,
    is_in_domain,
)
from core.tools.gateways.network import Network
from core.tools.gateways.program import run_program
from core.utils.lists import unique


# Those that work without a key. The others are skipped while they have none.
Source = Literal[
    "anubis",
    "commoncrawl",
    "crtname",
    "crtsh",
    "digitorus",
    "hackertarget",
    "hudsonrock",
    "rapiddns",
    "reconeer",
    "scanmalware",
    "shodanct",
    "sitedossier",
    "subdomaincenter",
    "submd",
    "thc",
    "threatcrowd",
    "waybackarchive",
]

# One word of a name, such as mail or vpn. In small letters at the end: Pydantic
# checks the pattern before to_lower.
Word = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern="^[A-Za-z0-9-]+$"),
    AfterValidator(str.lower),
]


class Found(BaseModel):
    """A line of its JSON: a name, and the source that knew it."""

    host: str


@tool(program="subfinder")
async def subfinder(
    network: Network,
    settings: SubfinderSettings,
    domain: Domain,
    all_sources: bool,
    recursive: bool,
    exclude_sources: list[Source],
    words: list[Word],
) -> list[Item]:
    """Finds the subdomains of a domain in many public sources at once, such
    as archives of the web, and records of DNS and of certificates.

    Args:
        domain: The domain, such as example.com, or a subdomain to look
            under, such as dev.example.com.
        all_sources: Also ask the slow sources: more names, but it can take
            minutes.
        recursive: Only the sources that also find names under a subdomain,
            such as a.dev.example.com. For a domain that is a subdomain.
        exclude_sources: Sources not to ask, such as one that already
            failed. Empty to ask every one.
        words: Keep only the names with one of these words, such as mail,
            vpn or dev. Empty to keep them all.
    """
    args = _build_args(
        network,
        settings,
        domain,
        all_sources=all_sources,
        recursive=recursive,
        exclude_sources=exclude_sources,
    )
    run = await run_program(
        "subfinder",
        args,
        max_seconds=settings.max_seconds,
    )

    names = _read_names(run.lines, domain)
    names = _keep_words(names, domain, words)
    items = [
        Item(name=domain, type=DomainResult.SUBDOMAIN, value=name)
        for name in names
    ]
    if run.error is not None:
        raise ToolError(run.error, results=items)

    return items


def _build_args(
    network: Network,
    settings: SubfinderSettings,
    domain: str,
    *,
    all_sources: bool,
    recursive: bool,
    exclude_sources: list[Source],
) -> list[str]:
    """Its values go after =, so that one that starts with - is not taken
    for another flag."""
    args = [
        f"-d={domain}",
        "-oJ",
        "-silent",
        "-nc",
        "-duc",
        f"-timeout={settings.timeout_seconds}",
    ]
    if all_sources:
        args.append("-all")
    if recursive:
        args.append("-recursive")
    if exclude_sources:
        args.append(f"-es={','.join(unique(exclude_sources))}")
    if network.proxy_url is not None:
        args.append(f"-proxy={network.proxy_url}")

    return args


def _read_names(lines: list[str], domain: str) -> list[str]:
    """The names under the domain, without repeating them. A source may give
    names of other domains, or a line that is not JSON."""
    names = set()
    for line in lines:
        try:
            found = Found.model_validate_json(line)
        except ValidationError:
            continue

        name = found.host.strip().lower().removeprefix("*.")
        if not is_domain(name) or name == domain:
            continue
        if is_in_domain(name, domain):
            names.add(name)

    return sorted(names)


def _keep_words(names: list[str], domain: str, words: list[str]) -> list[str]:
    """The names with one of the words before the domain: with mail, not
    every name of mailchimp.com."""
    if not words:
        return names

    kept = []
    for name in names:
        start = name.removesuffix(f".{domain}")
        for word in words:
            if word in start:
                kept.append(name)
                break

    return kept
