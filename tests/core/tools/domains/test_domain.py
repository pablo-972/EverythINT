import pytest

from core.tools.domains.domain import clean_domain, is_domain, is_in_domain


class TestIsDomain:
    @pytest.mark.parametrize(
        "text",
        [
            "example.com",
            "a.b.example.co.uk",
            "_dmarc.example.com",
            "x.xn--p1ai",
        ],
    )
    def test_accepts_a_domain(self, text: str) -> None:
        # Act
        result = is_domain(text)

        # Assert
        assert result

    @pytest.mark.parametrize(
        "text",
        ["", "localhost", "192.0.2.1", "a..com", "a b.com", "user@example.com"],
    )
    def test_rejects_what_is_not_one(self, text: str) -> None:
        # Act
        result = is_domain(text)

        # Assert
        assert not result


class TestIsInDomain:
    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("example.com", True),
            ("www.example.com", True),
            ("badexample.com", False),
            ("example.com.evil.net", False),
        ],
    )
    def test_only_takes_the_domain_and_its_subdomains(
        self,
        name: str,
        expected: bool,
    ) -> None:
        # Act
        result = is_in_domain(name, "example.com")

        # Assert
        assert result is expected


class TestCleanDomain:
    def test_removes_spaces_and_capitals(self) -> None:
        # Act
        result = clean_domain("  Example.COM ")

        # Assert
        assert result == "example.com"

    def test_removes_the_last_dot(self) -> None:
        # Act
        result = clean_domain("example.com.")

        # Assert
        assert result == "example.com"

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("españa.es", "xn--espaa-rta.es"),
            ("MÜLLER.de", "xn--mller-kva.de"),
            ("www.españa.es", "www.xn--espaa-rta.es"),
        ],
    )
    def test_encodes_an_international_domain(
        self,
        text: str,
        expected: str,
    ) -> None:
        # Act
        result = clean_domain(text)

        # Assert
        assert result == expected

    def test_fails_with_a_name_that_cannot_be_encoded(self) -> None:
        # Act
        with pytest.raises(ValueError, match="not a domain") as raised:
            clean_domain("a ñ.com")

        # Assert
        assert "a ñ.com" in str(raised.value)

    def test_fails_with_the_text_that_is_not_a_domain(self) -> None:
        # Act
        with pytest.raises(ValueError, match="not a domain") as raised:
            clean_domain("no domain")

        # Assert
        assert "no domain" in str(raised.value)
