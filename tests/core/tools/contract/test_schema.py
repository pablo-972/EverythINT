from typing import Annotated, Any

import pytest
from pydantic import Field, ValidationError

from config.sections.tools import DnsSettings
from core.tools.contract.schema import read_function
from core.tools.gateways.network import Network


async def lookup(
    network: Network,
    settings: DnsSettings,
    names: Annotated[list[str], Field(min_length=1)],
    limit: int = 10,
) -> list[Any]:
    """Looks up
    names.

    Args:
        names: The names,
            one by one.
        limit: How many.

    Returns:
        What it found.
    """
    return []


class TestReadFunction:
    def test_reads_what_the_tool_does_without_its_args(self) -> None:
        # Act
        description, _, _ = read_function(lookup)

        # Assert
        assert description == "Looks up names."

    def test_describes_the_parameters_of_the_model(self) -> None:
        # Act
        _, params, _ = read_function(lookup)

        # Assert
        properties = params.model_json_schema()["properties"]
        assert properties["names"]["description"] == "The names, one by one."
        assert properties["limit"]["description"] == "How many."

    def test_the_model_never_sees_what_the_code_gives(self) -> None:
        # Act
        _, params, given = read_function(lookup)

        # Assert
        assert given == {"network": Network, "settings": DnsSettings}
        assert set(params.model_fields) == {"names", "limit"}

    @pytest.mark.parametrize(
        "answer",
        [{}, {"names": []}, {"names": ["a"], "other": 1}],
    )
    def test_rejects_invalid_parameters(self, answer: dict[str, Any]) -> None:
        # Arrange
        _, params, _ = read_function(lookup)

        # Act
        with pytest.raises(ValidationError) as raised:
            params.model_validate(answer)

        # Assert
        assert raised.value.error_count() == 1

    def test_takes_the_default_of_a_parameter(self) -> None:
        # Arrange
        _, params, _ = read_function(lookup)

        # Act
        filled = params.model_validate({"names": ["a"]})

        # Assert
        assert filled.model_dump() == {"names": ["a"], "limit": 10}

    def test_fails_without_docstring(self) -> None:
        # Arrange
        async def silent() -> list[Any]:
            return []

        # Act
        with pytest.raises(TypeError) as raised:
            read_function(silent)

        # Assert
        assert str(raised.value) == "silent: no docstring"

    def test_fails_with_a_parameter_without_description(self) -> None:
        # Arrange
        async def vague(name: str) -> list[Any]:
            """Looks up a name."""
            return []

        # Act
        with pytest.raises(TypeError) as raised:
            read_function(vague)

        # Assert
        assert str(raised.value) == "vague: no description of ['name']"

    def test_fails_with_a_description_of_no_parameter(self) -> None:
        # Arrange
        async def wrong() -> list[Any]:
            """Looks up.

            Args:
                name: Not there.
            """
            return []

        # Act
        with pytest.raises(TypeError) as raised:
            read_function(wrong)

        # Assert
        assert str(raised.value) == "wrong: Args has no parameter ['name']"
