from datetime import UTC, datetime

from core.models.search import Evaluation, SearchResult, TaskResult
from core.report.build import build_report
from tests.core.ai.planning.builders import make_task_result
from tests.support.builders import make_finding, make_item


def make_search(*tasks: TaskResult, rounds: int = 1) -> SearchResult:
    """The last round achieves the request."""
    evaluations = []
    for number in range(1, rounds + 1):
        evaluation = Evaluation(
            is_achieved=number == rounds,
            missing="",
        )
        evaluations.append(evaluation)

    return SearchResult(
        request="find it",
        tasks=list(tasks),
        evaluations=evaluations,
        tokens=500,
    )


class TestBuildReport:
    def test_has_the_answer_of_the_agents_and_the_last_verdict(self) -> None:
        # Arrange
        search = make_search(make_task_result(answer="it has one"), rounds=2)

        # Act
        report = build_report(search)

        # Assert
        assert report.answer.text == "it has one"
        assert report.answer.achieved

    def test_says_when_the_answer_is_not_checked(self) -> None:
        # Arrange
        search = make_search(make_task_result(is_checked=False))

        # Act
        report = build_report(search)

        # Assert
        assert not report.answer.checked
        assert not report.agents["domains"].tasks[0].checked

    def test_puts_each_task_in_its_round(self) -> None:
        # Arrange
        search = make_search(
            make_task_result("a.com", round_=1),
            make_task_result("b.com", round_=2, missing="the mail"),
            rounds=2,
        )

        # Act
        report = build_report(search)

        # Assert
        targets = [[task.target for task in r.tasks] for r in report.planner]
        assert targets == [["a.com"], ["b.com"]]
        assert report.planner[1].tasks[0].missing == "the mail"

    def test_groups_what_was_found_once_by_name_and_type(self) -> None:
        # Arrange
        first = make_finding(make_item("2"), make_item("1"))
        second = make_finding(make_item("1"), make_item("x", name="a.com"))
        search = make_search(make_task_result(findings=[first, second]))

        # Act
        report = build_report(search)

        # Assert
        found = report.agents["domains"].found
        assert list(found) == ["a.com", "example.com"]
        assert found["a.com"] == {"a": ["x"]}
        assert found["example.com"] == {"a": ["2", "1"]}

    def test_each_step_has_all_that_its_tool_returned(self) -> None:
        # Arrange
        values = [str(number) for number in range(500)]
        first = make_finding(*[make_item(value) for value in values])
        second = make_finding(make_item("1"), error="HTTP 503")
        search = make_search(make_task_result(findings=[first, second]))

        # Act
        report = build_report(search)

        # Assert
        steps = report.agents["domains"].tasks[0].steps
        assert steps[0].found == {"example.com": {"a": values}}
        assert steps[1].found == {"example.com": {"a": ["1"]}}

    def test_groups_the_tasks_by_agent(self) -> None:
        # Arrange
        search = make_search(
            make_task_result(agent="people"),
            make_task_result(agent="domains"),
            make_task_result(agent="people"),
        )

        # Act
        report = build_report(search)

        # Assert
        tasks = {name: len(a.tasks) for name, a in report.agents.items()}
        assert tasks == {"people": 2, "domains": 1}

    def test_keeps_why_a_step_and_a_task_failed(self) -> None:
        # Arrange
        finding = make_finding(error="HTTP 503")
        search = make_search(
            make_task_result(findings=[finding], error="no model")
        )

        # Act
        report = build_report(search)

        # Assert
        task = report.agents["domains"].tasks[0]
        assert task.stopped == "no model"
        assert task.steps[0].error == "HTTP 503"

    def test_counts_each_result_once(self) -> None:
        # Arrange
        finding = make_finding(make_item("1"), make_item("2"))
        task = make_task_result(findings=[finding, finding])

        # Act
        stats = build_report(make_search(task)).stats

        # Assert
        assert stats.tools_run == 2
        assert stats.results == 2
        assert stats.tokens == 500

    def test_has_what_was_remembered_without_counting_it_as_run(self) -> None:
        # Arrange
        yesterday = datetime(2026, 1, 1, tzinfo=UTC)
        remembered = make_finding(make_item("1"))
        remembered.remembered_at = yesterday
        search = make_search(make_task_result(findings=[remembered]))

        # Act
        report = build_report(search)

        # Assert
        domains = report.agents["domains"]
        assert domains.found == {"example.com": {"a": ["1"]}}
        assert domains.tasks[0].steps[0].remembered_at == yesterday
        assert report.stats.tools_run == 0
        assert report.stats.results == 1
