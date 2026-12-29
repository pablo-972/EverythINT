from pathlib import Path

import pytest

from config.exceptions import ConfigError
from core.orchestrator import run_search
from tests.support.builders import load_defaults
from tests.support.fakes import FakeModel, choose, evaluate, plan


@pytest.fixture(autouse=True)
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "evint.db"
    monkeypatch.setattr("core.orchestrator.DB_PATH", path)


class TestRunSearch:
    async def test_gives_the_request_to_the_agent_of_each_task(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        model.answers = [
            plan("example.com"),
            choose("done", "it has one"),
            evaluate(achieved=True),
            # Nothing was looked up: the task goes again in the last round.
            choose("done", "it has one"),
            evaluate(achieved=True),
        ]

        # Act
        result = await run_search("the request", load_defaults())

        # Assert
        intro = model.requests[1]["messages"][0]["content"]
        assert "You investigate example.com" in intro
        assert "The user asked: the request" in intro
        assert result.answer == "it has one"
        assert result.evaluation.is_achieved

    async def test_fails_before_searching_without_the_section_of_an_agent(
        self,
        model: FakeModel,
    ) -> None:
        # Arrange
        settings = load_defaults().model_copy(update={"agents": {}})

        # Act
        with pytest.raises(ConfigError) as raised:
            await run_search("the IP", settings)

        # Assert
        assert str(raised.value) == "ai.toml has no [agents.domains]"
        assert model.requests == []
