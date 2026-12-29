import pytest
from pydantic import ValidationError

from core.ai.agents.turns.observe import observe
from tests.core.ai.agents.turns.builders import make_context
from tests.support import fakes
from tests.support.builders import make_item, make_result


RESULT = make_result(make_item("10 mail.example.com", type_="mx"))


class TestObserve:
    async def test_shows_the_results_as_data(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.observe("one server"))

        # Act
        await observe(make_context(chat), [RESULT])

        # Assert
        block = chat.prompts[0].partition("<results>")[2]
        assert "example.com mx 10 mail.example.com" in block
        assert "</results>" in block

    @pytest.mark.parametrize(
        "lead",
        ["example.com", "10 mail.example.com", "mail.example.com"],
    )
    async def test_a_lead_is_a_name_a_value_or_a_word_of_it(
        self,
        lead: str,
    ) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.observe("one server", lead))

        # Act
        observation = await observe(make_context(chat), [RESULT])

        # Assert
        assert observation.leads == [lead]

    async def test_an_invented_lead_does_not_lose_the_answer(self) -> None:
        # Arrange
        line = "example.com mx 10 mail.example.com"
        answer = fakes.observe("one server", "evil.test", line, "example.com")
        chat = fakes.FakeChat(answer)

        # Act
        observation = await observe(make_context(chat), [RESULT])

        # Assert
        assert observation.answer == "one server"
        assert observation.leads == ["example.com"]

    async def test_rejects_too_many_leads(self) -> None:
        # Arrange
        answer = fakes.observe("one", "example.com", "mail.example.com")
        context = make_context(fakes.FakeChat(answer), max_leads=1)

        # Act
        with pytest.raises(ValidationError) as raised:
            await observe(context, [RESULT])

        # Assert
        assert raised.value.errors()[0]["loc"] == ("leads",)
