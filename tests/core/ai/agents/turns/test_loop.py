from typing import Any

from core.ai.agents.turns.loop import AgentLoop
from tests.core.ai.agents.turns.builders import lookup, make_context
from tests.support.builders import make_finding, make_item
from tests.support.fakes import Answer, FakeChat, choose, observe


TARGET = {"names": ["example.com"]}
WWW = {"names": ["www.example.com"]}
FOUND_WWW = observe("there is www", "www.example.com")


def make_loop(
    chat: FakeChat,
    tools: Any,
    memory: Any,
    **settings: Any,
) -> AgentLoop:
    context = make_context(chat, **settings)
    return AgentLoop("domains", "the subdomains", context, tools, memory)


class TestSearch:
    async def test_goes_on_without_leads_until_all_is_answered(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(
            choose("lookup", "subdomains", "owner"),
            TARGET,
            observe("only www"),
            choose("register", "owner", answered="subdomains"),
            {"domain": "example.com"},
            observe("Ann has it"),
            choose("register", answered="all"),
        )
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.search()

        # Assert
        reasons = [finding.reason for finding in loop.context.findings]
        assert reasons == ["missing: subdomains, owner", "missing: owner"]
        assert loop.seen == ["only www", "Ann has it"]
        assert chat.answers == []

    async def test_follows_the_leads_it_sees(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(
            choose("lookup"),
            TARGET,
            FOUND_WWW,
            choose("lookup"),
            WWW,
            observe("nothing else"),
            choose("done"),
        )
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.search()

        # Assert
        params = [finding.result.params for finding in loop.context.findings]
        assert params == [TARGET, WWW]
        assert "Still to look into: www.example.com" in chat.prompts[3]

    async def test_stops_when_the_model_is_done(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"), TARGET, FOUND_WWW, choose("done"))
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.search()

        # Assert
        assert len(loop.context.findings) == 1
        assert loop.context.pending_leads() == ["www.example.com"]

    async def test_stops_after_max_steps(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"), TARGET, FOUND_WWW)
        loop = make_loop(chat, tools, memory, max_steps=1)

        # Act
        await loop.search()

        # Assert
        assert len(loop.context.findings) == 1

    async def test_does_not_run_a_repeated_step(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        repeat: list[Answer] = [choose("lookup"), TARGET]
        chat = FakeChat(*repeat, FOUND_WWW, *repeat, choose("done"))
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.search()

        # Assert
        assert tools.run.await_count == 1
        assert "You already ran lookup" in chat.prompts[5]

    async def test_stops_when_the_only_tool_keeps_repeating(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        repeat: list[Answer] = [choose("lookup"), TARGET]
        chat = FakeChat(*repeat, FOUND_WWW, *repeat, *repeat)
        loop = make_loop(chat, tools, memory, max_steps=10)
        loop.context.tools = (lookup,)

        # Act
        await loop.search()

        # Assert
        assert len(loop.context.findings) == 1
        assert chat.answers == []

    async def test_a_new_step_forgives_the_repeated_ones(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        repeat: list[Answer] = [choose("lookup"), TARGET]
        new_step = [choose("register"), {"domain": "example.com"}, FOUND_WWW]
        chat = FakeChat(
            *repeat,
            FOUND_WWW,
            *repeat,
            *new_step,
            *repeat,
            choose("done"),
        )
        loop = make_loop(chat, tools, memory, max_steps=10)

        # Act
        await loop.search()

        # Assert
        assert len(loop.context.findings) == 2
        assert chat.answers == []

    async def test_remembers_what_it_saw(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(
            choose("lookup"),
            TARGET,
            observe("only www"),
            choose("done"),
        )
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.search()

        # Assert
        [finding] = loop.context.findings
        memory.remember.assert_awaited_once_with(
            finding,
            model="ollama_chat/test",
        )
        assert finding.request == "the subdomains"
        assert finding.seen == "only www"


class TestLookBack:
    async def test_sees_old_results_without_taking_a_step(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(FOUND_WWW)
        loop = make_loop(chat, tools, memory)
        remembered = make_finding(make_item("www.example.com"))
        loop.context.findings = [remembered]

        # Act
        await loop.look_back()

        # Assert
        assert loop.seen == ["there is www"]
        assert loop.context.leads == ["www.example.com"]
        assert loop.context.findings == [remembered]
        memory.remember.assert_not_awaited()
