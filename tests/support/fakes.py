"""What takes the place of the models and of a DNS server: written answers."""

import base64
import json
from types import SimpleNamespace
from typing import Any

import httpx2
from dns import message, rcode, rrset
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


class FakeDnsServer:
    """A DNS over HTTPS server with these records: "<name> <type>" and the
    text of the answer. The rest is the status given."""

    def __init__(
        self,
        records: dict[str, list[str]],
        status: rcode.Rcode = rcode.NOERROR,
    ) -> None:
        self.records = records
        self.status = status

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        query = message.from_wire(self._read_wire(request))
        question = query.question[0]
        name = question.name.to_text(omit_final_dot=True)
        answer = message.make_response(query)

        key = f"{name} {question.rdtype.name}"
        if key in self.records:
            for line in self.records[key]:
                answer.answer.append(self._parse(line))
        else:
            answer.set_rcode(self.status)

        headers = {"Content-Type": "application/dns-message"}
        return httpx2.Response(200, content=answer.to_wire(), headers=headers)

    def _read_wire(self, request: httpx2.Request) -> bytes:
        if request.method == "POST":
            return request.content

        return base64.urlsafe_b64decode(request.url.params["dns"] + "===")

    def _parse(self, line: str) -> rrset.RRset:
        name, type_, value = line.split(" ", 2)
        return rrset.from_text(f"{name}.", 60, "IN", type_, value)


def choose(tool: str, *missing: str, answered: str = "") -> Answer:
    """With the parts of the request that are missing, "all" by default, and
    one that is answered, if given."""
    if not missing and not answered:
        missing = ("all",)

    parts = [{"part": part, "is_answered": False} for part in missing]
    if answered:
        parts.append({"part": answered, "is_answered": True})

    return {"parts": parts, "tool": tool}


def observe(answer: str, *leads: str) -> Answer:
    return {"answer": answer, "leads": list(leads)}


def plan(*targets: str, agent: str = "domains") -> Answer:
    tasks = [{"agent": agent, "target": name} for name in targets]
    return {"reason": "it is needed", "tasks": tasks}


def evaluate(*, achieved: bool, missing: str = "") -> Answer:
    return {"missing": missing, "is_achieved": achieved}
