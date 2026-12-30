from core.models.search import SearchResult, TaskResult
from tests.core.ai.planning.builders import make_task_result
from tests.support.builders import make_finding, make_item


def make_search(*tasks: TaskResult) -> SearchResult:
    return SearchResult(
        request="find it",
        tasks=list(tasks),
        evaluations=[],
        tokens=0,
    )


class TestAnswer:
    def test_is_the_one_of_the_agent_as_it_is(self) -> None:
        # Arrange
        search = make_search(make_task_result(answer="it has one"))

        # Act
        answer = search.answer

        # Assert
        assert answer == "it has one"

    def test_has_a_line_per_target(self) -> None:
        # Arrange
        search = make_search(
            make_task_result("a.com", answer="one"),
            make_task_result("b.com", answer="two"),
            make_task_result("a.com", answer="three", round_=2),
            make_task_result("b.com", answer="two", round_=2),
        )

        # Act
        answer = search.answer

        # Assert
        assert answer == "a.com: one three\nb.com: two"

    def test_leaves_out_the_tasks_that_found_nothing(self) -> None:
        # Arrange
        finding = make_finding(make_item())
        search = make_search(
            make_task_result(answer="nothing"),
            make_task_result(answer="it is 1", round_=2, findings=[finding]),
        )

        # Act
        answer = search.answer

        # Assert
        assert answer == "it is 1"

    def test_is_empty_when_no_agent_answered(self) -> None:
        # Arrange
        search = make_search(
            make_task_result("a.com", answer=""),
            make_task_result("b.com", answer=""),
        )

        # Act
        answer = search.answer

        # Assert
        assert answer == ""
