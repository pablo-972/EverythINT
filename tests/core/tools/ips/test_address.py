import pytest

from core.tools.ips.address import clean_ip


class TestCleanIp:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            (" 1.1.1.1 ", "1.1.1.1"),
            ("2606:4700:0:0::1111", "2606:4700::1111"),
            ("2606:4700::ABCD", "2606:4700::abcd"),
        ],
    )
    def test_writes_an_address_as_the_registries_do(
        self,
        text: str,
        expected: str,
    ) -> None:
        # Act
        result = clean_ip(text)

        # Assert
        assert result == expected

    @pytest.mark.parametrize(
        "text",
        ["", "example.com", "1.1.1", "1.1.1.256", "1.1.1.0/24"],
    )
    def test_fails_with_what_is_not_an_address(self, text: str) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_ip(text)

        # Assert
        assert str(raised.value) == f"not an IP address: {text}"

    @pytest.mark.parametrize(
        "text",
        ["192.168.1.1", "127.0.0.1", "192.0.2.1", "::1", "fe80::1"],
    )
    def test_fails_with_an_address_that_is_not_public(self, text: str) -> None:
        # Act
        with pytest.raises(ValueError) as raised:
            clean_ip(text)

        # Assert
        assert str(raised.value) == f"not a public IP address: {text}"
