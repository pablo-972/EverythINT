from typing import Any
from unittest.mock import AsyncMock

import pytest

from config.sections.ai import ProviderSettings
from core.ai.planner import Planner
from tests.core.ai.planning.builders import make_agent, make_agent_result
from tests.support.builders import make_planner_settings
from tests.support.fakes import FakeModel, evaluate, plan


def make_planner(**settings: Any) -> Planner:
    return Planner(
        make_planner_settings(**settings),
        ProviderSettings(),
        [make_agent()],
    )


@pytest.fixture
def run_task() -> AsyncMock:
    return AsyncMock(return_value=make_agent_result(tokens=100))


class TestPlanner:
    async def test_stops_when_the_request_is_achieved(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        model.answers = [plan("a.com", "b.com"), evaluate(achieved=True)]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        assert result.evaluation.is_achieved
        targets = [call.args[0].target for call in run_task.await_args_list]
        assert targets == ["a.com", "b.com"]

    async def test_plans_again_what_is_missing(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        model.answers = [
            plan("a.com"),
            evaluate(achieved=False, missing="the mail"),
            plan("mail.a.com"),
            evaluate(achieved=True),
        ]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        rounds = [(task.round, task.task.missing) for task in result.tasks]
        assert rounds == [(1, ""), (2, "the mail")]
        assert len(result.evaluations) == 2

    async def test_stops_after_max_rounds(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        model.answers = [plan("a.com"), evaluate(achieved=False, missing="all")]

        # Act
        planner = make_planner(max_rounds=1)
        result = await planner.search("find it", run_task)

        # Assert
        assert not result.evaluation.is_achieved
        assert run_task.await_count == 1

    async def test_adds_its_tokens_and_those_of_the_agents(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        model.answers = [plan("a.com", "b.com"), evaluate(achieved=True)]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        assert result.tokens == 2 * 15 + 2 * 100
