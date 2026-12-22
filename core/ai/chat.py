from dataclasses import dataclass, field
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


@dataclass
class Chat:
    """A chat with a model: it remembers what it saw and answered, so each
    prompt only adds what is new."""

    system: str
    model: ModelSettings
    provider: ProviderSettings
    messages: list[Message] = field(default_factory=list)
    tokens: int = 0
    """Of every answer and its retries, the prompts and the answers."""

    def __post_init__(self) -> None:
        self.messages.append({"role": "system", "content": self.system})

    async def ask[T: BaseModel](self, prompt: str, output_type: type[T]) -> T:
        """Add the prompt, and the answer as an output_type. After an invalid
        answer, the model gets the errors and tries again."""
        self.messages.append({"role": "user", "content": prompt})
        value = await self._ask_valid(output_type)
        self.messages.append(
            {"role": "assistant", "content": value.model_dump_json()},
        )
        return value

    async def _ask_valid[T: BaseModel](self, output_type: type[T]) -> T:
        request = _build_request(
            output_type,
            model=self.model,
            provider=self.provider,
        )
        # The retries only go in this copy: the chat never keeps an invalid
        # answer.
        messages_sent = list(self.messages)
        errors = ""

        for _ in range(self.model.retries + 1):
            response = await _send(request, messages_sent)
            self.tokens += response.usage.prompt_tokens
            self.tokens += response.usage.completion_tokens
            content = _get_content(response, model=self.model)

            try:
                return output_type.model_validate_json(content)
            except ValidationError as exc:
                errors = _describe_errors(exc)
                messages_sent += _build_retry_messages(content, errors)

        raise ModelError(f"invalid answer from {self.model.name}:\n{errors}")


def _build_request(
    output_type: type[BaseModel],
    *,
    model: ModelSettings,
    provider: ProviderSettings,
) -> dict[str, Any]:
    request: dict[str, Any] = {
        "model": model.name,
        "max_tokens": model.max_tokens,
        "timeout": provider.timeout_seconds,
        "api_base": provider.api_base,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": output_type.__name__,
                "schema": output_type.model_json_schema(),
            },
        },
    }
    if model.temperature is not None:
        request["temperature"] = model.temperature
    if model.seed is not None:
        request["seed"] = model.seed
    if provider.api_key is not None:
        request["api_key"] = provider.api_key.get_secret_value()

    # Last, so that they can change any value above.
    request.update(model.options)
    return request


async def _send(request: dict[str, Any], messages: list[Message]) -> Any:
    try:
        return await litellm.acompletion(**request, messages=messages)
    except LITELLM_ERRORS as exc:
        message = f"call to {request['model']} failed: {exc}"
        if "not found" in str(exc) and request["model"].startswith("ollama"):
            message = f"{message}\nrun: python main.py models pull"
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
