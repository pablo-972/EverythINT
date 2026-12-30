from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from config.exceptions import ConfigError
from core.ai.agents.registry import AGENTS
from core.orchestrator import _drop_unusable, run_search
from tests.support.builders import load_defaults, make_item, make_result
from tests.support.fakes import FakeModel, choose, evaluate, observe, plan


@pytest.fixture(autouse=True)
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "evint.db"
    monkeypatch.setattr("core.orchestrator.DB_PATH", path)


class TestRunSearch:
    async def test_gives_the_request_to_the_agent_of_each_task(
        self,
        model: FakeModel,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        run_tool = AsyncMock(return_value=make_result(make_item()))
        monkeypatch.setattr("core.tools.runner.ToolRunner.run", run_tool)
        model.answers = [
            plan("example.com"),
            choose("whois"),
            {"domain": "example.com"},
            observe("it has one"),
            choose("done"),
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


class TestDropUnusable:
    def test_leaves_out_the_tools_and_agents_that_cannot_run(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        monkeypatch.setattr("core.orchestrator.find_program", lambda _: None)
        monkeypatch.setattr(
            "core.orchestrator.find_browser_problem",
            lambda: "no screen",
        )

        # Act
        agents = _drop_unusable(AGENTS)

        # Assert
        tools = {
            agent.name: [tool.name for tool in agent.tools] for agent in agents
        }
        assert tools == {
            "domains": ["crtsh", "dns", "whois"],
            "ips": ["ip_whois", "reverse_dns"],
        }
