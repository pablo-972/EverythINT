import json
from dataclasses import dataclass, field

import httpx
from pydantic import BaseModel

from config.sections.ai import ModelSettings, ProviderSettings
from config.sections.tools import ToolsSettings
from core.ai.ask import Message, ask
from core.tools.base.result import Params, ToolResult
from core.tools.tool import Tool


# More may not fit in the context of a small model.
MAX_RESULT_LINES = 150
MAX_VALUE_LENGTH = 150

INTRO = """\
You investigate {target} with public information, using tools. You choose
what the program does and it does it. You only answer JSON.

Request of the user: {request}
"""


@dataclass
class Context:
    """One conversation with the model for the whole run: it remembers what
    it saw and what it answered, as in a chat."""
    target: str
    request: str
    model: ModelSettings
    provider: ProviderSettings
    client: httpx.AsyncClient
    tools: ToolsSettings
    messages: list[Message] = field(default_factory=list)
    steps: list[ToolResult] = field(default_factory=list)
    tokens: int = 0

    def __post_init__(self) -> None:
        intro = INTRO.format(target=self.target, request=self.request)
        self.messages.append({"role": "system", "content": intro})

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

    def has_run(self, tool: Tool, params: Params) -> bool:
        """Whether a step already ran the tool with these parameters, in any
        order."""
        return any(
            step.tool == tool.name
            and _sort_lists(step.params) == _sort_lists(params)
            for step in self.steps
        )


def describe_result(step: ToolResult) -> str:
    """The results of a step, delimited: they come from outside."""
    lines = [f"{step.tool} {json.dumps(step.params)}"]
    lines += [
        f"  {_clean(item.name)} {item.type} {_clean(item.value)}"
        for item in step.results[:MAX_RESULT_LINES]
    ]
    if len(step.results) > MAX_RESULT_LINES:
        lines.append(f"  and {len(step.results) - MAX_RESULT_LINES} more")
    if step.error:
        lines.append(f"  failed: {_clean(step.error)}")
    if not step.results and not step.error:
        lines.append("  nothing found")

    return "<results>\n" + "\n".join(lines) + "\n</results>"


def _sort_lists(params: Params) -> Params:
    return {
        key: sorted(value) if isinstance(value, list) else value
        for key, value in params.items()
    }


def _clean(text: str) -> str:
    """One short line that cannot close the block of the results."""
    line = " ".join(text.split()).replace("<", " ").replace(">", " ")
    return line[:MAX_VALUE_LENGTH]
