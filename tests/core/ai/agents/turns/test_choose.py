import pytest
from pydantic import ValidationError

from core.ai.agents.turns.choose import DONE, choose_tool, fill_params
from tests.core.ai.agents.turns.builders import lookup, make_context
from tests.support.fakes import FakeChat, choose


class TestChooseTool:
    async def test_returns_the_tool_and_why(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup", "the IP is missing"))

        # Act
        tool, reason = await choose_tool(make_context(chat))

        # Assert
        assert tool is lookup
        assert reason == "the IP is missing"

    async def test_returns_no_tool_when_it_is_done(self) -> None:
        # Arrange
        chat = FakeChat(choose(DONE))

        # Act
        tool, _ = await choose_tool(make_context(chat))

        # Assert
        assert tool is None

    async def test_rejects_a_tool_that_does_not_exist(self) -> None:
        # Arrange
        chat = FakeChat(choose("shell"))

        # Act
        with pytest.raises(ValidationError) as raised:
            await choose_tool(make_context(chat))

        # Assert
        assert raised.value.errors()[0]["loc"] == ("tool",)

    async def test_lists_the_tools_of_the_agent(self) -> None:
        # Arrange
        chat = FakeChat(choose(DONE))

        # Act
        await choose_tool(make_context(chat))

        # Assert
        assert "- lookup: Looks up names." in chat.prompts[0]
        assert "- register: Finds who" in chat.prompts[0]
        assert "You already ran" not in chat.prompts[0]

    async def test_tells_the_model_what_it_repeated(self) -> None:
        # Arrange
        chat = FakeChat(choose(DONE))

        # Act
        await choose_tool(make_context(chat), repeated="lookup")

        # Assert
        assert "You already ran lookup" in chat.prompts[0]


class TestFillParams:
    async def test_returns_the_parameters_of_the_model(self) -> None:
        # Arrange
        chat = FakeChat({"names": ["example.com"]})

        # Act
        params = await fill_params(make_context(chat), lookup, "why")

        # Assert
        assert params == {"names": ["example.com"]}

    async def test_describes_the_parameters(self) -> None:
        # Arrange
        chat = FakeChat({"names": []})

        # Act
        await fill_params(make_context(chat), lookup, "the IP is missing")

        # Assert
        assert "Because: the IP is missing" in chat.prompts[0]
        assert "- names: The names." in chat.prompts[0]
