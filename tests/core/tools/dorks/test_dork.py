from typing import Any

import pytest

from core.exceptions import ToolError
from core.tools.dorks.dork import write_dork


EMPTY: dict[str, Any] = {
    "words": "",
    "phrases": [],
    "sites": [],
    "filetypes": [],
    "in_title": [],
    "in_url": [],
    "in_text": [],
    "exclude_words": [],
    "exclude_sites": [],
    "after": "",
    "before": "",
}


class TestWriteDork:
    @pytest.mark.parametrize(
        ("filters", "dork"),
        [
            ({"words": " annual  report "}, "annual report"),
            ({"phrases": ["Jane Doe", "x"]}, '"Jane Doe" "x"'),
            ({"sites": ["a.com"]}, "site:a.com"),
            ({"sites": ["a.com", "b.com"]}, "site:a.com OR site:b.com"),
            (
                {"filetypes": ["pdf", "xlsx"]},
                "filetype:pdf OR filetype:xlsx",
            ),
            ({"in_title": ["index of"]}, 'intitle:"index of"'),
            ({"in_url": ["login"]}, "inurl:login"),
            ({"in_text": ["8.8.8.8"]}, 'intext:"8.8.8.8"'),
            (
                {"words": "a", "exclude_words": ["b", "c d"]},
                'a -b -"c d"',
            ),
            ({"words": "a", "exclude_sites": ["b.com"]}, "a -site:b.com"),
            (
                {"words": "a", "after": "2024", "before": "2025-01-31"},
                "a after:2024 before:2025-01-31",
            ),
        ],
    )
    def test_writes_each_filter_with_its_operator(
        self,
        filters: dict[str, Any],
        dork: str,
    ) -> None:
        # Arrange
        params = {**EMPTY, **filters}

        # Act
        written = write_dork(**params)

        # Assert
        assert written == dork

    @pytest.mark.parametrize("filters", [{}, {"exclude_words": ["a"]}])
    def test_fails_with_nothing_to_search_for(
        self,
        filters: dict[str, Any],
    ) -> None:
        # Arrange
        params = {**EMPTY, **filters}

        # Act
        with pytest.raises(ToolError) as raised:
            write_dork(**params)

        # Assert
        assert "nothing to search for" in str(raised.value)
