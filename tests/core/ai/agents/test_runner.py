from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from core.ai.agents.agent import Agent
from core.ai.agents.runner import MAX_LISTED, AgentRunner
from core.models.findings import Finding
from core.models.search import AgentResult, Task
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
    missing: str = "",
    others: Iterable[str] = (),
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
    task = Task(
        agent="domains",
        target="example.com",
        others=list(others),
        missing=missing,
    )
    return await runner.run(agent, task, "the subdomains")


def make_remembered(**changes: Any) -> Finding:
    values: dict[str, Any] = {
        "result": make_result(make_item("www.example.com")),
        "remembered_at": datetime.now(UTC) - timedelta(hours=2, minutes=1),
        "request": "earlier",
        "seen": "it has www",
    }
    return Finding(**{**values, **changes})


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
        assert len(result.findings) == 2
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
        assert len(result.findings) == 1
        memory.remember.assert_not_awaited()

    async def test_answers_with_the_results_the_model_did_not_look_at(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        items = [make_item(str(number)) for number in range(MAX_LISTED + 2)]
        tools.run.side_effect = [make_result(*items)]
        model.answers = [choose("lookup"), TARGET, "not JSON"]

        # Act
        result = await run_agent(tools, memory, retries=0)

        # Assert
        assert result.answer.startswith("example.com a 0, example.com a 1, ")
        assert result.answer.endswith(", and 2 more")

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
        assert result.findings == []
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


class TestIntro:
    @pytest.mark.parametrize(
        ("others", "is_told"),
        [([], False), (["a.com", "b.com"], True)],
    )
    async def test_says_which_part_of_the_request_is_its_own(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
        others: list[str],
        is_told: bool,
    ) -> None:
        # Arrange
        model.answers = [choose("done")]

        # Act
        await run_agent(tools, memory, others=others)

        # Assert
        intro = model.requests[0]["messages"][0]["content"]
        assert "The user asked: the subdomains" in intro
        told = "You only investigate example.com. Other agents investigate"
        assert (told in intro) == is_told
        assert ("a.com, b.com: ignore" in intro) == is_told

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
        memory.recall.return_value = [make_remembered()]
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
        remembered = make_remembered()
        memory.recall.return_value = [remembered]
        model.answers = [choose("done"), observe("it has www")]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        assert result.answer == "it has www"
        assert result.findings == [remembered]
        assert result.is_checked
        tools.run.assert_not_awaited()

    async def test_does_not_repeat_what_it_remembers(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        memory.recall.return_value = [make_remembered()]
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

    async def test_adds_what_it_finds_to_what_it_remembers(
        self,
        model: FakeModel,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        memory.recall.return_value = [make_remembered()]
        model.answers = [
            choose("register"),
            {"domain": "example.com"},
            observe("Ann has it"),
        ]

        # Act
        result = await run_agent(tools, memory)

        # Assert
        remembered = [finding.is_remembered for finding in result.findings]
        assert remembered == [True, False]
        assert result.answer == "Ann has it"
