from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import create_autospec

import httpx
import pytest
from ollama import AsyncClient, ListResponse, ProgressResponse, ResponseError

from config.settings import Settings
from core.exceptions import ModelError
from core.setup.local_models import (
    find_local_models,
    pull_models,
    remove_models,
)
from tests.support.builders import (
    load_defaults,
    make_agent_settings,
    make_planner_settings,
)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Any:
    """An Ollama that only has a:latest."""
    installed = ListResponse.Model(model="a:latest")
    mock = create_autospec(AsyncClient, instance=True)
    mock.list.return_value = ListResponse(models=[installed])
    module = "core.setup.local_models"
    monkeypatch.setattr(f"{module}.AsyncClient", lambda host: mock)
    return mock


def make_settings(planner: str, *agents: str) -> Settings:
    sections = {name: make_agent_settings(name=name) for name in agents}
    changes = {
        "planner": make_planner_settings(name=planner),
        "agents": sections,
    }
    return load_defaults().model_copy(update=changes)


async def cut_download() -> AsyncIterator[ProgressResponse]:
    yield ProgressResponse(status="pulling", completed=5, total=10)
    raise httpx.RemoteProtocolError("connection closed")


async def download() -> AsyncIterator[ProgressResponse]:
    yield ProgressResponse(status="starting")
    yield ProgressResponse(status="pulling", completed=5, total=10)


class TestFindLocalModels:
    def test_gives_each_model_of_ollama_once_with_its_tag(self) -> None:
        # Arrange
        settings = make_settings(
            "ollama_chat/a",
            "ollama/a:latest",
            "ollama_chat/b:2b",
            "openai/gpt",
        )

        # Act
        models = find_local_models(settings)

        # Assert
        assert models == ["a:latest", "b:2b"]


class TestPullModels:
    async def test_only_pulls_what_ollama_does_not_have(
        self,
        client: Any,
    ) -> None:
        # Arrange
        client.pull.return_value = download()
        progress: list[tuple[str, int, int]] = []

        # Act
        pulled = await pull_models(
            make_settings("ollama_chat/a", "ollama_chat/b"),
            lambda *part: progress.append(part),
        )

        # Assert
        assert pulled == ["b:latest"]
        assert progress == [("b:latest", 0, 0), ("b:latest", 5, 10)]

    async def test_says_which_model_it_cannot_pull(self, client: Any) -> None:
        # Arrange
        client.pull.side_effect = ResponseError("no such model")

        # Act
        with pytest.raises(ModelError) as raised:
            await pull_models(make_settings("ollama_chat/b"), lambda *_: None)

        # Assert
        assert str(raised.value) == "cannot pull b:latest: no such model"

    async def test_says_that_the_download_was_cut(self, client: Any) -> None:
        # Arrange
        client.pull.return_value = cut_download()

        # Act
        with pytest.raises(ModelError) as raised:
            await pull_models(make_settings("ollama_chat/b"), lambda *_: None)

        # Assert
        assert str(raised.value) == "cannot pull b:latest: connection closed"

    @pytest.mark.parametrize(
        ("failure", "reason"),
        [
            (ConnectionError("refused"), "refused"),
            (ResponseError("broken", 500), "broken"),
            (httpx.ReadTimeout(""), "ReadTimeout"),
        ],
    )
    async def test_says_why_it_cannot_reach_ollama(
        self,
        client: Any,
        failure: Exception,
        reason: str,
    ) -> None:
        # Arrange
        client.list.side_effect = failure

        # Act
        with pytest.raises(ModelError) as raised:
            await pull_models(make_settings("ollama_chat/b"), lambda *_: None)

        # Assert
        assert str(raised.value) == f"cannot reach Ollama: {reason}"


class TestRemoveModels:
    async def test_removes_each_model_once(self, client: Any) -> None:
        # Arrange
        settings = make_settings("ollama_chat/b")

        # Act
        removed = await remove_models(settings, ["a", "a:latest", "b"])

        # Assert
        assert removed == ["a:latest"]
        client.delete.assert_awaited_once_with("a:latest")

    async def test_removes_those_of_the_settings_without_any(
        self,
        client: Any,
    ) -> None:
        # Arrange
        settings = make_settings("ollama_chat/a")

        # Act
        removed = await remove_models(settings, [])

        # Assert
        assert removed == ["a:latest"]
