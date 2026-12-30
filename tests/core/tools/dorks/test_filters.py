import pytest

from core.tools.dorks.filters import (
    clean_day,
    clean_filetypes,
    clean_site,
    clean_sites,
    clean_text,
    clean_texts,
)


class TestCleanText:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("  Jane   Doe ", "Jane Doe"),
            ('"Jane Doe"', "Jane Doe"),
            ("Example.COM", "example.com"),
            ("192.0.2.1", "192.0.2.1"),
        ],
    )
    def test_writes_it_as_the_tools_take_it(
        self,
        text: str,
        expected: str,
    ) -> None:
        # Act
        cleaned = clean_text(text)

        # Assert
        assert cleaned == expected

    @pytest.mark.parametrize("text", ["", "  ", '""'])
    def test_rejects_an_empty_one(self, text: str) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_text(text)

        # Assert
        assert "nothing to search for" in str(raised.value)


class TestCleanTexts:
    def test_drops_the_empty_and_the_repeated(self) -> None:
        # Act
        cleaned = clean_texts(["", " a  b ", '"a b"', "c"])

        # Assert
        assert cleaned == ["a b", "c"]


class TestCleanSite:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("GitHub.com", "github.com"),
            ("https://github.com/Torvalds/", "github.com/Torvalds"),
            ("*.example.com", "example.com"),
            (".edu", "edu"),
            ("españa.es", "xn--espaa-rta.es"),
        ],
    )
    def test_takes_a_domain_its_end_or_a_folder(
        self,
        text: str,
        expected: str,
    ) -> None:
        # Act
        site = clean_site(text)

        # Assert
        assert site == expected

    @pytest.mark.parametrize("text", ["linkedin", "a.com/x y", 'a.com/"'])
    def test_rejects_what_is_not_a_site(self, text: str) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_site(text)

        # Assert
        assert "not a" in str(raised.value)

    def test_drops_the_empty_and_the_repeated(self) -> None:
        # Act
        sites = clean_sites(["", "a.com", "A.com"])

        # Assert
        assert sites == ["a.com"]


class TestCleanFiletypes:
    def test_takes_them_with_or_without_dot(self) -> None:
        # Act
        filetypes = clean_filetypes([".PDF", "pdf", "", "xlsx"])

        # Assert
        assert filetypes == ["pdf", "xlsx"]

    def test_rejects_what_is_not_an_extension(self) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_filetypes(["pdf OR doc"])

        # Assert
        assert "not the extension" in str(raised.value)


class TestCleanDay:
    @pytest.mark.parametrize("text", ["", "2024", "2024-01-31"])
    def test_takes_a_year_a_day_or_none(self, text: str) -> None:
        # Act
        day = clean_day(text)

        # Assert
        assert day == text

    def test_rejects_anything_else(self) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_day("last week")

        # Assert
        assert "not a year" in str(raised.value)
