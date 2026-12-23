from typing import Any

from core.ai.agents.turns.loop import AgentLoop
from tests.core.ai.agents.turns.builders import make_context
from tests.support.builders import make_item, make_result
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


class TestFollowLeads:
    async def test_stops_when_no_lead_is_left(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(choose("lookup", "why"), TARGET, observe("only www"))
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.follow_leads()

        # Assert
        [step] = loop.steps
        assert step.reason == "why"
        assert step.seen == "only www"
        assert loop.seen == ["only www"]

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
        )
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.follow_leads()

        # Assert
        params = [step.result.params for step in loop.steps]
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
        await loop.follow_leads()

        # Assert
        assert len(loop.steps) == 1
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
        await loop.follow_leads()

        # Assert
        assert len(loop.steps) == 1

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
        await loop.follow_leads()

        # Assert
        assert tools.run.await_count == 1
        assert "You already ran lookup" in chat.prompts[5]

    async def test_stops_when_the_model_keeps_repeating(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        repeat: list[Answer] = [choose("lookup"), TARGET]
        chat = FakeChat(*repeat, FOUND_WWW, *repeat, *repeat)
        loop = make_loop(chat, tools, memory, max_steps=10)

        # Act
        await loop.follow_leads()

        # Assert
        assert len(loop.steps) == 1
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
        await loop.follow_leads()

        # Assert
        assert len(loop.steps) == 2
        assert chat.answers == []

    async def test_remembers_what_it_saw(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(choose("lookup"), TARGET, observe("only www"))
        loop = make_loop(chat, tools, memory)

        # Act
        await loop.follow_leads()

        # Assert
        memory.remember.assert_awaited_once_with(
            loop.steps[0].result,
            request="the subdomains",
            model="ollama_chat/test",
            seen="only www",
            leads=[],
        )


class TestLookBack:
    async def test_sees_old_results_without_taking_a_step(
        self,
        tools: Any,
        memory: Any,
    ) -> None:
        # Arrange
        chat = FakeChat(FOUND_WWW)
        loop = make_loop(chat, tools, memory)
        remembered = make_result(make_item("www.example.com"))

        # Act
        await loop.look_back([remembered])

        # Assert
        assert loop.seen == ["there is www"]
        assert loop.context.leads == ["www.example.com"]
        assert loop.steps == []
        memory.remember.assert_not_awaited()
