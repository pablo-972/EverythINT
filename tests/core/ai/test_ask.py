from typing import Any, Literal

import litellm
import pytest
from pydantic import BaseModel, SecretStr

from config.sections.ai import ModelSettings, ProviderSettings
from core.ai.ask import Answer, ask
from core.exceptions import ModelError


QUESTION = [{"role": "user", "content": "which agent?"}]

VALID = '{"agent": "web"}'
INVALID = '{"agent": "telegram"}'


class Choice(BaseModel):
    agent: Literal["web", "infra"]


class FakeModel:
    """Stands for LiteLLM: gives the answers in order and keeps the calls."""

    def __init__(self, *answers: str, finish_reason: str = "stop") -> None:
        self.answers = list(answers)
        self.finish_reason = finish_reason
        self.calls: list[dict[str, Any]] = []

    async def complete(self, **arguments: Any) -> litellm.ModelResponse:
        # The conversation grows between calls: keep what it was now.
        messages = list(arguments["messages"])
        self.calls.append({**arguments, "messages": messages})
        return litellm.ModelResponse(
            choices=[
                {
                    "finish_reason": self.finish_reason,
                    "message": {"content": self.answers.pop(0)},
                },
            ],
            usage={"prompt_tokens": 10, "completion_tokens": 5},
        )


async def ask_fake(
    fake: FakeModel,
    monkeypatch: pytest.MonkeyPatch,
    *,
    model: ModelSettings | None = None,
    provider: ProviderSettings | None = None,
) -> Answer[Choice]:
    monkeypatch.setattr(litellm, "acompletion", fake.complete)
    return await ask(
        QUESTION,
        Choice,
        model=model or ModelSettings(),
        provider=provider or ProviderSettings(),
    )


async def test_valid_answer_becomes_an_object(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer = await ask_fake(FakeModel(VALID), monkeypatch)

    assert answer.value == Choice(agent="web")
    assert answer.attempts == 1


async def test_the_model_gets_the_json_schema(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeModel(VALID)

    await ask_fake(fake, monkeypatch)

    schema = fake.calls[0]["response_format"]["json_schema"]["schema"]
    assert schema["properties"]["agent"]["enum"] == ["web", "infra"]


async def test_settings_reach_the_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeModel(VALID)
    provider = ProviderSettings(
        api_base="http://ollama:11434",
        api_key=SecretStr("abc"),
        options={"num_ctx": 4096},
    )

    await ask_fake(
        fake,
        monkeypatch,
        model=ModelSettings(name="openai/some-model"),
        provider=provider,
    )

    call = fake.calls[0]
    assert call["model"] == "openai/some-model"
    assert call["api_base"] == "http://ollama:11434"
    assert call["api_key"] == "abc"
    assert call["num_ctx"] == 4096


async def test_invalid_answer_is_retried_with_its_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeModel(INVALID, VALID)

    answer = await ask_fake(fake, monkeypatch)

    assert answer.value.agent == "web"
    assert answer.attempts == 2
    assert answer.prompt_tokens == 20
    assert answer.completion_tokens == 10

    question, wrong_answer, correction = fake.calls[1]["messages"]
    assert question == QUESTION[0]
    assert wrong_answer == {"role": "assistant", "content": INVALID}
    assert "- agent: Input should be 'web' or 'infra'" in correction["content"]


async def test_the_messages_of_the_caller_do_not_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await ask_fake(FakeModel(INVALID, VALID), monkeypatch)

    assert len(QUESTION) == 1


async def test_model_that_never_gets_it_right_is_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeModel(INVALID, "", "not json")

    with pytest.raises(ModelError, match="invalid answer"):
        await ask_fake(fake, monkeypatch, model=ModelSettings(retries=2))

    assert len(fake.calls) == 3


async def test_answer_cut_by_max_tokens_is_not_retried(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = FakeModel('{"agent": "w', VALID, finish_reason="length")

    with pytest.raises(ModelError, match="max_tokens"):
        await ask_fake(fake, monkeypatch)

    assert len(fake.calls) == 1


async def test_litellm_errors_become_model_errors() -> None:
    with pytest.raises(ModelError, match="failed"):
        await ask(
            QUESTION,
            Choice,
            model=ModelSettings(name="not-a-provider/model"),
            provider=ProviderSettings(),
        )
