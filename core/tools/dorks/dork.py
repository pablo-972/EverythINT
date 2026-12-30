from core.exceptions import ToolError
from core.utils.text import join_lines


def write_dork(
    *,
    words: str,
    phrases: list[str],
    sites: list[str],
    filetypes: list[str],
    in_title: list[str],
    in_url: list[str],
    in_text: list[str],
    exclude_words: list[str],
    exclude_sites: list[str],
    after: str,
    before: str,
) -> str:
    """Every filter with its operator, in one search. They come cleaned."""
    wanted = [
        join_lines(words),
        *(f'"{phrase}"' for phrase in phrases),
        _any_of("site", sites),
        _any_of("filetype", filetypes),
        *(f"intitle:{_quote(text)}" for text in in_title),
        *(f"inurl:{_quote(text)}" for text in in_url),
        *(f"intext:{_quote(text)}" for text in in_text),
    ]
    if not any(wanted):
        raise ToolError("nothing to search for: fill words or a filter")

    limits = [
        *(f"-{_quote(text)}" for text in exclude_words),
        *(f"-site:{site}" for site in exclude_sites),
        f"after:{after}" if after else "",
        f"before:{before}" if before else "",
    ]
    return " ".join(part for part in wanted + limits if part)


def _any_of(operator: str, values: list[str]) -> str:
    """site:a.com, or site:a.com OR site:b.com. Without parentheses: with
    them, Google ignores the filter."""
    return " OR ".join(f"{operator}:{value}" for value in values)


def _quote(text: str) -> str:
    """An operator only takes one word, unless it has quotes."""
    if text.isalnum():
        return text

    return f'"{text}"'
