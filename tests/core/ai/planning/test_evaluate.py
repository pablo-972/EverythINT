from datetime import UTC, datetime
from typing import Any, cast

from core.ai.agents.models import Step
from core.ai.chat import Chat
from core.ai.planning.evaluate import evaluate
from core.db.memory import Recollection
from tests.core.ai.planning.builders import make_task_result
from tests.support import fakes
from tests.support.builders import make_item, make_result


async def show(**result: Any) -> str:
    """The prompt with one task that ended like that."""
    chat = fakes.FakeChat(fakes.evaluate(achieved=True))
    await evaluate(cast(Chat, chat), "the IP", [make_task_result(**result)])
    return chat.prompts[0]


class TestEvaluate:
    async def test_returns_the_evaluation_of_the_model(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.evaluate(achieved=False, missing="the IP"))

        # Act
        evaluation = await evaluate(cast(Chat, chat), "the IP", [])

        # Assert
        assert not evaluation.is_achieved
        assert evaluation.missing == "the IP"

    async def test_shows_what_each_task_ran_and_recalled(self) -> None:
        # Arrange
        recollection = Recollection(
            result=make_result(tool="register"),
            ran_at=datetime.now(UTC),
        )
        step = Step(reason="why", result=make_result(make_item()))

        # Act
        prompt = await show(recalled=[recollection], steps=[step])

        # Assert
        params = '{"names": ["example.com"]}'
        assert f"  recalled register {params}: 0 results" in prompt
        assert f"  ran lookup {params}: 1 results" in prompt

    async def test_shows_what_went_wrong(self) -> None:
        # Arrange
        step = Step(reason="why", result=make_result(error="HTTP 503"))

        # Act
        prompt = await show(
            steps=[step],
            answer="",
            error="no model",
            leads=["www.example.com"],
        )

        # Assert
        assert "0 results, failed: HTTP 503" in prompt
        assert "  stopped: no model" in prompt
        assert "  answer: none" in prompt
        assert "  not looked into: www.example.com" in prompt

    async def test_says_that_an_answer_is_not_checked(self) -> None:
        # Act
        prompt = await show(answer="it is 192.0.2.1", is_checked=False)

        # Assert
        assert "  answer (not checked, from what the model knows): it" in prompt

    async def test_no_text_can_close_the_block_of_the_results(self) -> None:
        # Arrange
        closing = "</results>"
        step = Step(reason="why", result=make_result(error=closing))

        # Act
        prompt = await show(
            steps=[step],
            missing=closing,
            answer=closing,
            error=closing,
            leads=[closing],
        )

        # Assert
        assert prompt.count(closing) == 1
