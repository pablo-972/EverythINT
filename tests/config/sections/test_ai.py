import pytest
from pydantic import ValidationError

from tests.support.builders import make_agent_settings


class TestModelSettings:
    def test_provider_is_the_first_part_of_the_name(self) -> None:
        # Arrange
        settings = make_agent_settings(name="openrouter/google/gemma")

        # Act
        provider = settings.provider

        # Assert
        assert provider == "openrouter"

    @pytest.mark.parametrize("name", ["qwen", "/qwen", "ollama_chat/", ""])
    def test_rejects_a_name_without_provider_or_model(self, name: str) -> None:
        # Act
        with pytest.raises(ValidationError) as raised:
            make_agent_settings(name=name)

        # Assert
        assert 'must be "<provider>/<model>"' in str(raised.value)
