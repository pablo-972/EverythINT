import pytest

from config.exceptions import ConfigError
from config.sections.base import SettingsSection
from config.sections.tools import DnsSettings
from tests.support.builders import load_defaults


class UnknownSettings(SettingsSection):
    pass


class TestToolsSettings:
    def test_finds_the_section_of_a_class(self) -> None:
        # Arrange
        tools = load_defaults().tools

        # Act
        section = tools.section_of(DnsSettings)

        # Assert
        assert section is tools.dns

    def test_fails_without_a_section_of_that_class(self) -> None:
        # Arrange
        tools = load_defaults().tools

        # Act
        with pytest.raises(ConfigError) as raised:
            tools.section_of(UnknownSettings)

        # Assert
        assert "UnknownSettings" in str(raised.value)
