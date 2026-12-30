import re
from typing import Annotated

from pydantic import AfterValidator

from core.tools.domains.domain import clean_domain
from core.utils.lists import unique
from core.utils.text import join_lines


# The end of a domain, to search in all of them: es, edu, gov.
SUFFIX = re.compile(r"[a-z]{2,3}")

FILETYPE = re.compile(r"[a-z0-9]{1,5}")

DAY = re.compile(r"\d{4}(-\d{2}-\d{2})?")


def clean_text(text: str) -> str:
    """In one line, without the quotes, which the code writes. A domain is
    written as the tools take it."""
    cleaned = _drop_quotes(text)
    if not cleaned:
        raise ValueError("nothing to search for")

    try:
        return clean_domain(cleaned)
    except ValueError:
        return cleaned


def clean_texts(texts: list[str]) -> list[str]:
    """Without the empty ones: small models write them for a list they do
    not need."""
    cleaned = [_drop_quotes(text) for text in texts]
    return unique(text for text in cleaned if text)


def clean_sites(sites: list[str]) -> list[str]:
    return unique(clean_site(site) for site in sites if site.strip())


def clean_site(text: str) -> str:
    """A domain, the end of one or a folder of one: github.com, edu or
    github.com/torvalds, also from its whole address."""
    site = text.strip().removeprefix("https://").removeprefix("http://")
    host, slash, folder = site.partition("/")
    host = host.lower().removeprefix("*").strip(".")
    if not SUFFIX.fullmatch(host):
        host = clean_domain(host)
    if re.search(r'[\s"]', folder):
        raise ValueError(f"not a site: {text}")

    return f"{host}{slash}{folder}".rstrip("/")


def clean_filetypes(filetypes: list[str]) -> list[str]:
    cleaned = []
    for text in filetypes:
        filetype = text.strip().lower().removeprefix(".")
        if not filetype:
            continue
        if not FILETYPE.fullmatch(filetype):
            raise ValueError(f"not the extension of a file: {text}")
        cleaned.append(filetype)

    return unique(cleaned)


def clean_day(text: str) -> str:
    day = text.strip()
    if day and not DAY.fullmatch(day):
        raise ValueError(f"not a year nor a day such as 2024-01-31: {text}")

    return day


def _drop_quotes(text: str) -> str:
    return join_lines(text.replace('"', " "))


Texts = Annotated[list[str], AfterValidator(clean_texts)]
Sites = Annotated[list[str], AfterValidator(clean_sites)]
Filetypes = Annotated[list[str], AfterValidator(clean_filetypes)]
Day = Annotated[str, AfterValidator(clean_day)]
