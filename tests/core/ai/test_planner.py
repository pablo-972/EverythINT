from typing import Any
from unittest.mock import AsyncMock

import pytest

from config.sections.ai import ProviderSettings
from core.ai.planner import CHECK, NOT_JUDGED, Planner
from core.exceptions import ModelError
from tests.core.ai.planning.builders import make_agent, make_agent_result
from tests.support.builders import make_planner_settings
from tests.support.fakes import FakeModel, evaluate, plan


# The model answers this, and again when it is asked to correct it.
FAILS = ["not JSON", "not JSON"]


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

    @pytest.mark.parametrize("achieved", [True, False])
    async def test_looks_again_at_what_was_not_checked(
        self,
        model: FakeModel,
        run_task: AsyncMock,
        achieved: bool,
    ) -> None:
        # Arrange
        checked = make_agent_result()
        run_task.side_effect = [
            make_agent_result(answer="I know it", is_checked=False),
            checked,
            checked,
        ]
        model.answers = [
            plan("a.com", "b.com"),
            evaluate(achieved=achieved),
            evaluate(achieved=True),
        ]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        rounds = [(task.round, task.task.target) for task in result.tasks]
        assert rounds == [(1, "a.com"), (1, "b.com"), (2, "a.com")]
        assert result.tasks[2].task.missing == CHECK
        assert [e.is_achieved for e in result.evaluations] == [False, True]
        assert result.is_checked

    async def test_keeps_what_nobody_could_check(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        run_task.return_value = make_agent_result(is_checked=False)
        model.answers = [plan("a.com"), evaluate(achieved=True)]

        # Act
        planner = make_planner(max_rounds=1)
        result = await planner.search("find it", run_task)

        # Assert
        assert result.evaluation.is_achieved
        assert not result.is_checked

    async def test_fails_if_there_is_no_first_plan(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        model.answers = [*FAILS]

        # Act
        with pytest.raises(ModelError):
            await make_planner().search("find it", run_task)

        # Assert
        assert run_task.await_count == 0

    async def test_keeps_what_was_found_if_the_evaluation_fails(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        run_task.return_value = make_agent_result(answer="it is 192.0.2.1")
        model.answers = [plan("a.com"), *FAILS]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        assert result.answer == "it is 192.0.2.1"
        assert not result.evaluation.is_achieved
        assert result.evaluation.missing == NOT_JUDGED

    async def test_keeps_what_was_found_if_it_cannot_plan_again(
        self,
        model: FakeModel,
        run_task: AsyncMock,
    ) -> None:
        # Arrange
        run_task.return_value = make_agent_result(answer="it is 192.0.2.1")
        model.answers = [
            plan("a.com"),
            evaluate(achieved=False, missing="the mail"),
            *FAILS,
        ]

        # Act
        result = await make_planner().search("find it", run_task)

        # Assert
        assert result.answer == "it is 192.0.2.1"
        assert not result.evaluation.is_achieved
        assert result.evaluation.missing == "the mail"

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
