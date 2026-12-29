from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from core.ai.agents.models import Agent, AgentResult
from core.ai.agents.runner import AgentRunner
from core.db.memory import Recollection
from core.exceptions import AgentError
from core.tools.domains.domain import clean_domain
from tests.core.ai.agents.turns.builders import lookup, register
from tests.support.builders import (
    load_defaults,
    make_agent_settings,
    make_item,
    make_result,
)
from tests.support.fakes import FakeModel, choose, observe


TARGET = {"names": ["example.com"]}
WWW = {"names": ["www.example.com"]}


async def run_agent(
    tools: Any,
    memory: Any,
    *,
    target: str = "example.com",
    missing: str = "",
    **changes: Any,
) -> AgentResult:
    agent = Agent(
        name="domains",
        description="Finds domains.",
        tools=(lookup, register),
        clean_target=clean_domain,
    )
    sections = {"domains": make_agent_settings(**changes)}
    settings = load_defaults().model_copy(update={"agents": sections})
    runner = AgentRunner(settings, tools, memory)
    return await runner.run(agent, target, "the subdomains", missing=missing)


def make_recollection(**changes: Any) -> Recollection:
    values: dict[str, Any] = {
        "result": make_result(make_item("www.example.com")),
        "ran_at": datetime.now(UTC) - timedelta(hours=2, minutes=1),
        "request": "earlier",
        "seen": "it has www",
    }
    return Recollection(**{**values, **changes})


class TestRun:
    async def test_the_answer_has_what_it_saw_in_each_step(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [
            choose("lookup"),
            TARGET,
            observe("there is www", "www.example.com"),
            choose("lookup"),
            WWW,
            observe("nothing else"),
        ]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        assert result.answer == "there is www nothing else"
        assert len(result.steps) == 2
        assert result.leads == []

    async def test_uses_the_model_of_its_agent(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [choose("done")]

        # Act
        await run_agent(tools, memory, name="ollama_chat/its-own")

        # Assert
        provider = load_defaults().providers["ollama_chat"]
        assert model.requests[0]["model"] == "ollama_chat/its-own"
        assert model.requests[0]["api_base"] == provider.api_base

    async def test_keeps_what_it_found_when_the_model_fails(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [choose("lookup"), TARGET, "not JSON"]

        # Act
        result = await run_agent(tools, memory, retries=0)

        # Assert
        assert result.error is not None
        assert "invalid answer" in result.error
        assert len(result.steps) == 1
        memory.remember.assert_not_awaited()

    async def test_marks_what_the_model_knows_as_not_checked(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [choose("done", "it has www")]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        assert result.answer == "it has www"
        assert not result.is_checked
        assert result.steps == []
        memory.remember.assert_not_awaited()

    async def test_counts_the_tokens_of_its_chat(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [choose("lookup"), TARGET, observe("only www")]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        assert result.tokens == 45

    async def test_fails_with_a_target_it_cannot_take(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Act
        with pytest.raises(AgentError) as raised:
            await run_agent(tools, memory, target="somebody")

        # Assert
        assert str(raised.value) == "not a domain: somebody"
        assert model.requests == []


class TestIntro:
    async def test_says_what_earlier_rounds_did_not_find(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        model.answers = [choose("done")]

        # Act
        await run_agent(tools, memory, missing="the\nmail")

        # Assert
        intro = model.requests[0]["messages"][0]["content"]
        assert "Still missing: the mail" in intro

    async def test_has_what_earlier_searches_found(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        memory.recall.return_value = [make_recollection()]
        model.answers = [choose("done"), observe("it has www")]

        # Act
        await run_agent(tools, memory)

        # Assert
        intro = model.requests[0]["messages"][0]["content"]
        assert 'lookup {"names": ["example.com"]}, 2 hours ago' in intro
        assert 'seen for "earlier": it has www' in intro


class TestMemory:
    async def test_answers_from_what_it_remembers(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        recollection = make_recollection()
        memory.recall.return_value = [recollection]
        model.answers = [choose("done"), observe("it has www")]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        assert result.answer == "it has www"
        assert result.steps == []
        assert result.recalled == [recollection]
        assert result.is_checked
        tools.run.assert_not_awaited()

    async def test_does_not_repeat_what_it_remembers(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        memory.recall.return_value = [make_recollection()]
        model.answers = [
            choose("lookup"),
            TARGET,
            choose("done"),
            observe("it has www"),
        ]

        # Act
        await run_agent(tools, memory)

        # Assert
        tools.run.assert_not_awaited()
