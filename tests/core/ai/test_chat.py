from typing import Any

import pytest
from litellm.exceptions import APIConnectionError
from pydantic import BaseModel, SecretStr

from config.sections.ai import ProviderSettings
from core.ai.chat import Chat
from core.exceptions import ModelError
from tests.support.builders import make_agent_settings
from tests.support.fakes import FakeModel


class Count(BaseModel):
    number: int


def make_chat(**changes: Any) -> Chat:
    return Chat("Count.", make_agent_settings(**changes), ProviderSettings())


class TestAsk:
    async def test_returns_the_answer_as_its_class(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [{"number": 3}]

        # Act
        answer = await make_chat().ask("How many?", Count)

        # Assert
        assert answer == Count(number=3)

    async def test_remembers_what_was_said(self, model: FakeModel) -> None:
        # Arrange
        model.answers = [{"number": 3}, {"number": 4}]
        chat = make_chat()
        await chat.ask("How many?", Count)

        # Act
        await chat.ask("And now?", Count)

        # Assert
        messages = model.requests[1]["messages"]
        assert [message["content"] for message in messages] == [
            "Count.",
            "How many?",
            '{"number":3}',
            "And now?",
        ]

    async def test_sends_the_errors_of_an_invalid_answer(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [{"number": "many"}, {"number": 3}]

        # Act
        answer = await make_chat().ask("How many?", Count)

        # Assert
        assert answer == Count(number=3)
        assert "- number:" in model.prompt(1)

    async def test_forgets_the_invalid_answers(self, model: FakeModel) -> None:
        # Arrange
        model.answers = ["many", {"number": 3}]
        chat = make_chat()

        # Act
        await chat.ask("How many?", Count)

        # Assert
        roles = [message["role"] for message in chat.messages]
        assert roles == ["system", "user", "assistant"]
        assert chat.messages[-1]["content"] == '{"number":3}'

    async def test_fails_after_its_retries(self, model: FakeModel) -> None:
        # Arrange
        model.answers = ["many", "a lot"]

        # Act
        with pytest.raises(ModelError) as raised:
            await make_chat(retries=1).ask("How many?", Count)

        # Assert
        assert "invalid answer from ollama_chat/test" in str(raised.value)
        assert len(model.requests) == 2

    async def test_does_not_try_again_after_a_cut_answer(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = ['{"numb']
        model.finish_reason = "length"

        # Act
        with pytest.raises(ModelError) as raised:
            await make_chat(max_tokens=7).ask("How many?", Count)

        # Assert
        assert "cut at 7 tokens" in str(raised.value)
        assert len(model.requests) == 1

    async def test_counts_the_tokens_of_the_retries_too(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = ["many", {"number": 3}]
        chat = make_chat()

        # Act
        await chat.ask("How many?", Count)

        # Assert
        assert chat.tokens == 30

    async def test_says_how_to_pull_a_missing_model(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [APIConnectionError("not found", "ollama", "test")]

        # Act
        with pytest.raises(ModelError) as raised:
            await make_chat().ask("How many?", Count)

        # Assert
        assert "python main.py models pull" in str(raised.value)


class TestRequest:
    async def test_does_not_send_what_is_not_set(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [{"number": 3}]

        # Act
        await make_chat().ask("How many?", Count)

        # Assert
        assert not {"temperature", "seed", "api_key"} & model.requests[0].keys()

    async def test_sends_the_schema_and_the_settings_of_the_model(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [{"number": 3}]
        settings = make_agent_settings(
            temperature=0.0,
            options={"num_ctx": 1024},
        )
        provider = ProviderSettings(api_key=SecretStr("key"))

        # Act
        await Chat("Count.", settings, provider).ask("How many?", Count)

        # Assert
        request = model.requests[0]
        schema = request["response_format"]["json_schema"]["schema"]
        assert schema == Count.model_json_schema()
        assert request["temperature"] == 0.0
        assert request["num_ctx"] == 1024
        assert request["api_key"] == "key"
