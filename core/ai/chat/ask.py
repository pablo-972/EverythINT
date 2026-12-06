import time
from dataclasses import dataclass
from typing import Any

import litellm
from litellm.exceptions import LITELLM_EXCEPTION_TYPES
from pydantic import BaseModel, ValidationError

from config.sections.ai import ModelSettings, ProviderSettings
from core.exceptions import ModelError


# One turn of the chat: {"role": "user", "content": "..."}.
Message = dict[str, str]

LITELLM_ERRORS: tuple[type[Exception], ...] = tuple(LITELLM_EXCEPTION_TYPES)

RETRY_INSTRUCTION = (
    "Your answer is not valid:\n{errors}\n"
    "Answer again, following the JSON schema."
)

# Otherwise LiteLLM prints help links on errors.
litellm.suppress_debug_info = True


@dataclass(frozen=True)
class Answer[T: BaseModel]:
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
    """Ask a model for an output_type. After an invalid answer, it gets the
    errors and tries again."""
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
    api_key = provider.api_key
    return {
        **model.options,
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
        # Trying again would cut it at the same point.
        raise ModelError(
            f"answer from {model.name} cut at {model.max_tokens} tokens: "
            "raise its max_tokens",
        )

    content: str | None = choice.message.content
    if content is None:
        return ""

    return content


def _describe_errors(exc: ValidationError) -> str:
    lines = []
    for error in exc.errors():
        parts = [str(part) for part in error["loc"]]
        # An error of the whole answer has no field.
        location = ".".join(parts) if parts else "answer"
        lines.append(f"- {location}: {error['msg']}")

    return "\n".join(lines)


def _build_retry_messages(content: str, errors: str) -> list[Message]:
    return [
        {"role": "assistant", "content": content},
        {"role": "user", "content": RETRY_INSTRUCTION.format(errors=errors)},
    ]
