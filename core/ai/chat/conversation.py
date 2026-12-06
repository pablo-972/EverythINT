from dataclasses import dataclass, field

from pydantic import BaseModel

from config.sections.ai import ModelSettings, ProviderSettings
from core.ai.chat.ask import Message, ask


@dataclass
class Conversation:
    """A chat with a model: it remembers what it saw and what it answered,
    so each prompt only adds what is new."""
    system: str
    model: ModelSettings
    provider: ProviderSettings
    messages: list[Message] = field(default_factory=list)
    tokens: int = 0

    def __post_init__(self) -> None:
        self.messages.append({"role": "system", "content": self.system})

    async def ask[T: BaseModel](self, prompt: str, output_type: type[T]) -> T:
        """Add the prompt to the conversation, and the answer after it."""
        self.messages.append({"role": "user", "content": prompt})
        answer = await ask(
            self.messages,
            output_type,
            model=self.model,
            provider=self.provider,
        )
        self.messages.append(
            {"role": "assistant", "content": answer.value.model_dump_json()},
        )
        self.tokens += answer.prompt_tokens + answer.completion_tokens
        return answer.value
