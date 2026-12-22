from pathlib import Path

import pytest

from core.exceptions import ReportError
from core.report.save import ReportFormat, save_report
from tests.support.builders import make_report


class TestSaveReport:
    @pytest.mark.parametrize(
        ("report_format", "extension"),
        [
            (ReportFormat.JSON, ".json"),
            (ReportFormat.CSV, ".csv"),
            (ReportFormat.STIX, ".stix.json"),
        ],
    )
    def test_writes_one_file_in_a_new_folder(
        self,
        tmp_path: Path,
        report_format: ReportFormat,
        extension: str,
    ) -> None:
        # Arrange
        folder = tmp_path / "new" / "reports"

        # Act
        path = save_report(make_report(), report_format, folder)

        # Assert
        assert list(folder.iterdir()) == [path]
        assert path.name.startswith("search-")
        assert path.name.endswith(extension)
        assert path.read_text(encoding="utf-8")

    def test_says_that_it_cannot_write_there(self, tmp_path: Path) -> None:
        # Arrange
        file = tmp_path / "file"
        file.write_text("not a folder", encoding="utf-8")

        # Act
        with pytest.raises(ReportError) as raised:
            save_report(make_report(), ReportFormat.JSON, file)

        # Assert
        assert str(raised.value).startswith("cannot save the report: ")
