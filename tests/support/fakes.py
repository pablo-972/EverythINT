"""What takes the place of the models: written answers, given in order."""

import json
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel


Answer = dict[str, Any]


class FakeModel:
    """In place of LiteLLM. An answer can also be text that is not JSON, or
    an exception to raise."""

    def __init__(self) -> None:
        self.answers: list[Answer | str | Exception] = []
        self.requests: list[dict[str, Any]] = []
        self.finish_reason = "stop"

    async def complete(self, **request: Any) -> Any:
        # A copy: the chat goes on adding messages to its list.
        self.requests.append({**request, "messages": [*request["messages"]]})
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer

        content = answer if isinstance(answer, str) else json.dumps(answer)
        message = SimpleNamespace(content=content)
        choice = SimpleNamespace(
            finish_reason=self.finish_reason,
            message=message,
        )
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)
        return SimpleNamespace(choices=[choice], usage=usage)

    def prompt(self, index: int) -> str:
        """The last message of that request."""
        content: str = self.requests[index]["messages"][-1]["content"]
        return content


class FakeChat:
    """In place of Chat, without its retries: an invalid answer raises the
    ValidationError."""

    def __init__(self, *answers: Answer) -> None:
        self.answers = list(answers)
        self.prompts: list[str] = []

    async def ask[T: BaseModel](self, prompt: str, output_type: type[T]) -> T:
        self.prompts.append(prompt)
        return output_type.model_validate(self.answers.pop(0))


def choose(tool: str, reason: str = "it is needed") -> Answer:
    return {"reason": reason, "tool": tool}


def observe(answer: str, *leads: str) -> Answer:
    return {"answer": answer, "leads": list(leads)}


def plan(*targets: str, agent: str = "domains") -> Answer:
    tasks = []
    for name in targets:
        question = f"the IP of {name}"
        tasks.append({"agent": agent, "target": name, "question": question})
    return {"reason": "it is needed", "tasks": tasks}


def evaluate(*, achieved: bool, missing: str = "") -> Answer:
    return {"answer": "done", "is_achieved": achieved, "missing": missing}
