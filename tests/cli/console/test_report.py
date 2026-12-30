from datetime import UTC, datetime
from typing import Any

from cli.console.report import MAX_VALUES, NOT_CHECKED, render_report
from core.report.models import StepReport
from tests.support.builders import make_report


def make_step(**changes: Any) -> StepReport:
    values: dict[str, Any] = {
        "tool": "dns",
        "remembered_at": None,
        "reason": "the IP is missing",
        "params": {"domains": ["a.com", "b.com"], "limit": 3},
        "results": 2,
        "error": None,
        "seen": "one address",
        "leads": [],
        "found": {},
    }
    return StepReport(**{**values, **changes})


class TestRender:
    def test_shows_no_parameter_left_empty(self) -> None:
        # Arrange
        step = make_step(params={"words": "a", "sites": [], "after": ""})

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert "words: a" in text
        assert "sites" not in text
        assert "after" not in text

    def test_shows_an_achieved_answer(self) -> None:
        # Act
        text = render_report(make_report(achieved=True))

        # Assert
        assert "✓ 192.0.2.1" in text
        assert "✓ achieved" in text

    def test_shows_what_is_missing(self) -> None:
        # Act
        text = render_report(make_report(achieved=False, missing="the mail"))

        # Assert
        assert "✗ 192.0.2.1" in text
        assert "missing: the mail" in text

    def test_an_answer_that_is_not_checked_has_no_tick(self) -> None:
        # Act
        text = render_report(make_report(achieved=True, checked=False))

        # Assert
        assert "? 192.0.2.1" in text
        assert text.count(NOT_CHECKED) == 2

    def test_names_the_columns_of_the_planner(self) -> None:
        # Act
        lines = render_report(make_report()).splitlines()

        # Assert
        columns = ["Round", "Agent", "Target", "Missing", "Evaluation"]
        assert columns in [line.split() for line in lines]

    def test_shows_a_step_with_its_parameters(self) -> None:
        # Act
        text = render_report(make_report(steps=[make_step()]))

        # Assert
        assert "dns  domains: a.com, b.com · limit: 3" in text
        assert "2 results" in text
        assert "the IP is missing" in text

    def test_leaves_a_line_between_the_steps_and_the_answer(self) -> None:
        # Act
        text = render_report(make_report(steps=[make_step()]))

        # Assert
        lines = [line.split() for line in text.splitlines()]
        answer = lines.index(["answer", "It", "has", "one", "address."])
        assert lines[answer - 1] == []
        assert lines[answer - 2] == ["saw", "one", "address"]

    def test_shows_why_a_step_failed(self) -> None:
        # Act
        text = render_report(make_report(steps=[make_step(error="HTTP 503")]))

        # Assert
        lines = [line.split() for line in text.splitlines()]
        assert ["error", "HTTP", "503"] in lines

    def test_marks_what_was_remembered_and_does_not_number_it(self) -> None:
        # Arrange
        ran_at = datetime(2026, 1, 2, 1, tzinfo=UTC)
        steps = [make_step(tool="whois", remembered_at=ran_at), make_step()]

        # Act
        text = render_report(make_report(steps=steps))

        # Assert
        assert "- › whois" in text  # noqa: RUF001
        assert "2 hours ago, remembered" in text
        assert "1 › dns" in text  # noqa: RUF001

    def test_a_long_error_leaves_room_for_the_parameters(self) -> None:
        # Arrange
        step = make_step(error="a very long reason " * 10)

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert "dns  domains: a.com, b.com · limit: 3" in text

    def test_shows_what_a_step_found_before_what_the_model_saw(self) -> None:
        # Arrange
        step = make_step(found={"example.com": {"a": ["192.0.2.7"]}})

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert text.index("192.0.2.7") < text.index("one address")

    def test_shows_what_was_found_in_a_remembered_step(self) -> None:
        # Arrange
        step = make_step(
            remembered_at=datetime(2026, 1, 2, 1, tzinfo=UTC),
            found={"example.com": {"a": ["192.0.2.7"]}},
        )

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert "192.0.2.7" in text

    def test_counts_the_values_that_do_not_fit(self) -> None:
        # Arrange
        values = [str(number) for number in range(MAX_VALUES + 2)]
        step = make_step(found={"example.com": {"a": values}})

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert "0, 1, 2, 3, 4 … and 2 more" in text

    def test_never_reads_a_value_as_markup(self) -> None:
        # Arrange
        step = make_step(found={"example.com": {"txt": ["[bold]text[/bold]"]}})

        # Act
        text = render_report(make_report(steps=[step]))

        # Assert
        assert "[bold]text[/bold]" in text
