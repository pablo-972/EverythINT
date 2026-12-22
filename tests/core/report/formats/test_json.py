from core.report.formats.json import render
from core.report.models import Report
from tests.support.builders import make_report


class TestRender:
    def test_has_the_whole_report(self) -> None:
        # Arrange
        report = make_report({"example.com": {"a": ["192.0.2.1"]}})

        # Act
        text = render(report)

        # Assert
        assert Report.model_validate_json(text) == report
