from config.sections.tools import WebSearchSettings
from core.models.results import Item
from core.tools.dorks.dork import write_dork
from core.tools.dorks.filters import Day, Filetypes, Sites, Texts
from core.tools.dorks.google import search_google
from core.tools.gateways.browser import Browser
from core.tools.tool import tool
from core.utils.logger import get_logger


logger = get_logger(__name__)


@tool
async def web_search(
    browser: Browser,
    settings: WebSearchSettings,
    words: str,
    phrases: Texts,
    sites: Sites,
    filetypes: Filetypes,
    in_title: Texts,
    in_url: Texts,
    in_text: Texts,
    exclude_words: Texts,
    exclude_sites: Sites,
    after: Day,
    before: Day,
) -> list[Item]:
    """Searches the web with a dork: the pages and files that have some words
    and follow every filter, with the address, the title and a piece of the
    text of each one. Only use the filters that the request needs.

    Args:
        words: Words to search for, in any order, without operators. Empty if
            the filters are enough.
        phrases: Texts that must appear exactly so, such as a user name, an
            IP address, an email or the full name of a person.
        sites: Only pages of one of these sites, such as github.com. Empty
            for the whole web.
        filetypes: Only files of one of these types, such as pdf, xlsx or
            txt. Empty for any page.
        in_title: Texts that must be in the title of the page.
        in_url: Texts that must be in the address of the page, such as login.
        in_text: Texts that must be in the text of the page.
        exclude_words: Leave out the pages with one of these texts.
        exclude_sites: Leave out these sites.
        after: Only pages from this year or day on, such as 2024 or
            2024-01-31. Empty for any.
        before: Only pages until this year or day. Empty for any.
    """
    dork = write_dork(
        words=words,
        phrases=phrases,
        sites=sites,
        filetypes=filetypes,
        in_title=in_title,
        in_url=in_url,
        in_text=in_text,
        exclude_words=exclude_words,
        exclude_sites=exclude_sites,
        after=after,
        before=before,
    )
    logger.info("dork: %s", dork)

    return await search_google(browser, settings, dork)
