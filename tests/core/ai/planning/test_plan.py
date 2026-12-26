from typing import cast

import pytest
from pydantic import ValidationError

from core.ai.chat import Chat
from core.ai.planning.models import Plan, Task
from core.ai.planning.plan import plan_tasks, replan_tasks
from tests.core.ai.planning.builders import make_agent
from tests.support import fakes


AGENTS = [make_agent("domains"), make_agent("people")]


async def plan(chat: fakes.FakeChat, max_tasks: int = 3) -> Plan:
    return await plan_tasks(cast(Chat, chat), AGENTS, max_tasks, "find it")


async def replan(chat: fakes.FakeChat, done: list[Task]) -> Plan:
    return await replan_tasks(cast(Chat, chat), AGENTS, 3, "the mail", done)


class TestPlanTasks:
    async def test_cleans_the_targets(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.plan(" Example.COM "))

        # Act
        result = await plan(chat)

        # Assert
        assert result.tasks[0].target == "example.com"
        assert result.tasks[0].missing == ""

    async def test_joins_the_tasks_of_one_agent_on_one_target(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.plan("a.com", "b.com", "A.com"))

        # Act
        result = await plan(chat)

        # Assert
        assert [task.target for task in result.tasks] == ["a.com", "b.com"]

    @pytest.mark.parametrize(
        "answer",
        [
            fakes.plan("somebody"),
            fakes.plan("a.com", agent="hackers"),
            fakes.plan(),
            fakes.plan("a.com", "b.com", "c.com", "d.com"),
        ],
        ids=["target", "agent", "no tasks", "too many tasks"],
    )
    async def test_rejects_an_invalid_plan(self, answer: fakes.Answer) -> None:
        # Arrange
        chat = fakes.FakeChat(answer)

        # Act
        with pytest.raises(ValidationError) as raised:
            await plan(chat, max_tasks=3)

        # Assert
        assert raised.value.errors()[0]["loc"][0] == "tasks"

    async def test_lists_the_agents(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.plan("a.com"))

        # Act
        await plan(chat)

        # Assert
        assert "- domains: Finds domains." in chat.prompts[0]
        assert "- people: Finds people." in chat.prompts[0]


class TestReplanTasks:
    async def test_the_code_sets_what_is_missing(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.plan("a.com"))

        # Act
        result = await replan(chat, done=[])

        # Assert
        assert result.tasks[0].missing == "the mail"

    async def test_lists_each_task_already_done_once(self) -> None:
        # Arrange
        chat = fakes.FakeChat(fakes.plan("a.com"))
        done = [
            Task(agent="domains", target="a.com", question="the IP"),
            Task(agent="domains", target="b.com", question="the IP"),
            Task(
                agent="domains",
                target="a.com",
                question="the mail",
                missing="the IP",
            ),
        ]

        # Act
        await replan(chat, done)

        # Assert
        expected = "Already done: domains on a.com; domains on b.com\n"
        assert expected in chat.prompts[0]
