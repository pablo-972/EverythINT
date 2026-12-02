import time
from dataclasses import dataclass
from typing import Any

import litellm
from litellm.exceptions import LITELLM_EXCEPTION_TYPES
from pydantic import BaseModel, ValidationError

from config.project import RETRY_INSTRUCTION
from config.sections.ai import ModelSettings, ProviderSettings
from core.exceptions import ModelError


Message = dict[str, str]

LITELLM_ERRORS: tuple[type[Exception], ...] = tuple(LITELLM_EXCEPTION_TYPES)

# LiteLLM prints help links on errors; ModelError already reports them.
litellm.suppress_debug_info = True


@dataclass(frozen=True)
class Answer[T: BaseModel]:
    """A validated answer, and what all its attempts used."""

    value: T
    attempts: int
    prompt_tokens: int
    completion_tokens: int
    duration_seconds: float


async def ask[T: BaseModel](
    messages: list[Message],
    output_type: type[T],
    *,
    model: ModelSettings,
    provider: ProviderSettings,
) -> Answer[T]:
    """Ask a model for an answer that follows the JSON schema of output_type.

    After an invalid answer the model gets the errors and tries again, up to
    model.retries times. Raises ModelError if it never gets it right."""
    request = _build_request(output_type, model=model, provider=provider)
    conversation = list(messages)
    prompt_tokens = 0
    completion_tokens = 0
    errors = ""
    started = time.perf_counter()

    for attempt in range(1, model.retries + 2):
        response = await _send(request, conversation)
        prompt_tokens += response.usage.prompt_tokens
        completion_tokens += response.usage.completion_tokens
        content = _get_content(response, model=model)

        try:
            value = output_type.model_validate_json(content)
        except ValidationError as exc:
            errors = _describe_errors(exc)
            conversation += _build_retry_messages(content, errors)
            continue

        return Answer(
            value=value,
            attempts=attempt,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            duration_seconds=time.perf_counter() - started,
        )

    raise ModelError(f"invalid answer from {model.name}:\n{errors}")


def _build_request(
    output_type: type[BaseModel],
    *,
    model: ModelSettings,
    provider: ProviderSettings,
) -> dict[str, Any]:
    """Everything LiteLLM needs except the messages."""
    api_key = provider.api_key
    return {
        **provider.options,
        "model": model.name,
        "temperature": model.temperature,
        "seed": model.seed,
        "max_tokens": model.max_tokens,
        "timeout": provider.timeout_seconds,
        "api_base": provider.api_base,
        "api_key": api_key.get_secret_value() if api_key else None,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": output_type.__name__,
                "schema": output_type.model_json_schema(),
            },
        },
    }


async def _send(request: dict[str, Any], messages: list[Message]) -> Any:
    try:
        return await litellm.acompletion(**request, messages=messages)
    except LITELLM_ERRORS as exc:
        message = f"call to {request['model']} failed: {exc}"
        raise ModelError(message) from exc


def _get_content(response: Any, *, model: ModelSettings) -> str:
    choice = response.choices[0]
    if choice.finish_reason == "length":
        # Another attempt would be cut at the same point.
        raise ModelError(
            f"answer from {model.name} cut at {model.max_tokens} tokens: "
            "raise model.max_tokens",
        )

    return choice.message.content or ""


def _describe_errors(exc: ValidationError) -> str:
    lines = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"]) or "answer"
        lines.append(f"- {location}: {error['msg']}")

    return "\n".join(lines)


def _build_retry_messages(content: str, errors: str) -> list[Message]:
    return [
        {"role": "assistant", "content": content},
        {"role": "user", "content": RETRY_INSTRUCTION.format(errors=errors)},
    ]
