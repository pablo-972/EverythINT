import pytest

from core.report.formats.csv import render
from tests.support.builders import make_report


class TestRender:
    def test_has_a_row_per_value(self) -> None:
        # Arrange
        report = make_report({"example.com": {"a": ["1", "2"], "txt": ["x,y"]}})

        # Act
        text = render(report)

        # Assert
        assert text.splitlines() == [
            "agent,name,type,value",
            "domains,example.com,a,1",
            "domains,example.com,a,2",
            'domains,example.com,txt,"x,y"',
        ]

    @pytest.mark.parametrize("start", ["=", "+", "-", "@"])
    def test_a_spreadsheet_does_not_run_a_value(self, start: str) -> None:
        # Arrange
        report = make_report({"example.com": {"txt": [f"{start}cmd()"]}})

        # Act
        text = render(report)

        # Assert
        assert text.splitlines()[1] == f"domains,example.com,txt,'{start}cmd()"
