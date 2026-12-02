from pathlib import Path

import httpx


DATA_PATH = Path(__file__).parent / "data"


class FakeWeb:
    """Stands for the internet: gives the answers in order and keeps the
    requests. An exception is raised instead of answered."""

    def __init__(self, *answers: httpx.Response | Exception) -> None:
        self.answers = list(answers)
        self.requests: list[httpx.Request] = []

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self._answer))

    def _answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer

        return answer


def saved_answer(filename: str) -> httpx.Response:
    """A real answer of a service, saved in tests/data."""
    return httpx.Response(200, content=(DATA_PATH / filename).read_bytes())
