import pytest
from pydantic import ValidationError

from core.ai.agents.turns.choose import DONE, choose_tool, fill_params
from tests.core.ai.agents.turns.builders import lookup, make_context
from tests.support.builders import make_result
from tests.support.fakes import FakeChat, choose


REQUEST = "the IP and the owner"


class TestChooseTool:
    async def test_returns_the_tool_and_what_is_missing(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup", "IP", "mail", answered="owner"))
        context = make_context(chat, results=[make_result()])

        # Act
        tool, reason = await choose_tool(context, REQUEST)

        # Assert
        assert tool is lookup
        assert reason == "missing: IP, mail"

    async def test_returns_no_tool_when_the_model_stops(self) -> None:
        # Arrange
        chat = FakeChat(choose(DONE, "owner"))
        context = make_context(chat, results=[make_result()])

        # Act
        tool, reason = await choose_tool(context, REQUEST)

        # Assert
        assert tool is None
        assert reason == "missing: owner"

    async def test_returns_no_tool_when_every_part_is_answered(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup", answered="IP"))
        context = make_context(chat, results=[make_result()])

        # Act
        tool, _ = await choose_tool(context, REQUEST)

        # Assert
        assert tool is None

    async def test_nothing_is_answered_before_a_tool_runs(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup", answered="IP"))

        # Act
        tool, reason = await choose_tool(make_context(chat), REQUEST)

        # Assert
        assert tool is lookup
        assert reason == "missing: IP"

    @pytest.mark.parametrize("name", ["shell", DONE])
    async def test_rejects_what_it_cannot_choose_first(self, name: str) -> None:
        # Arrange
        chat = FakeChat(choose(name))

        # Act
        with pytest.raises(ValidationError) as raised:
            await choose_tool(make_context(chat), REQUEST)

        # Assert
        assert raised.value.errors()[0]["loc"] == ("tool",)

    async def test_gives_the_request_and_the_tools(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"))

        # Act
        await choose_tool(make_context(chat), REQUEST)

        # Assert
        assert "The user asked: the IP and the owner" in chat.prompts[0]
        assert "- lookup: Looks up names." in chat.prompts[0]
        assert "- register: Finds who" in chat.prompts[0]
        assert "You already ran" not in chat.prompts[0]

    async def test_leaves_out_the_tool_it_repeated(self) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"))
        context = make_context(chat, results=[make_result()])

        # Act
        with pytest.raises(ValidationError):
            await choose_tool(context, REQUEST, repeated="lookup")

        # Assert
        assert "You already ran lookup" in chat.prompts[0]
        assert "- lookup:" not in chat.prompts[0]

    async def test_keeps_the_tool_it_repeated_if_it_is_the_only_one(
        self,
    ) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"))
        context = make_context(chat, results=[make_result()])
        context.tools = (lookup,)

        # Act
        tool, _ = await choose_tool(context, REQUEST, repeated="lookup")

        # Assert
        assert tool is lookup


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
