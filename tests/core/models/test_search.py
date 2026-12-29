import pytest

from core.models.search import SearchResult
from tests.core.ai.planning.builders import make_task_result


class TestSearchResult:
    @pytest.mark.parametrize("target", ["example.com", "other.com"])
    def test_only_the_last_answer_on_a_target_counts(self, target: str) -> None:
        # Arrange
        search = SearchResult(
            request="find it",
            tasks=[
                make_task_result("example.com", is_checked=False),
                make_task_result(target, round_=2),
            ],
            evaluations=[],
            tokens=0,
        )

        # Act
        is_checked = search.is_checked

        # Assert
        assert is_checked == (target == "example.com")
