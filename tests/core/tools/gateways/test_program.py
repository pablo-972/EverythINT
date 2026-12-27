import os
import sys
from pathlib import Path

import pytest

from core.exceptions import ToolError
from core.tools.gateways.program import ProgramRun, find_program, run_program


FILE_NAME = "lookup.exe" if os.name == "nt" else "lookup"


@pytest.fixture
def bin_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty .evint/bin, and nothing in the PATH."""
    path = tmp_path / "bin"
    path.mkdir()
    monkeypatch.setattr("core.tools.gateways.program.BIN_PATH", path)
    monkeypatch.setenv("PATH", "")
    return path


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The home folder of lookup, a program that is Python itself."""
    tools_path = tmp_path / "tools"
    monkeypatch.setattr("core.tools.gateways.program.TOOLS_PATH", tools_path)
    monkeypatch.setattr(
        "core.tools.gateways.program.find_program",
        lambda name: Path(sys.executable),
    )
    return tools_path / "lookup"


async def run(code: str, max_seconds: float = 30) -> ProgramRun:
    return await run_program("lookup", ["-c", code], max_seconds=max_seconds)


class TestFindProgram:
    def test_finds_the_one_that_setup_installed(self, bin_path: Path) -> None:
        # Arrange
        program = bin_path / FILE_NAME
        program.touch()

        # Act
        found = find_program("lookup")

        # Assert
        assert found == program

    def test_finds_it_in_the_path_otherwise(
        self,
        bin_path: Path,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        program = tmp_path / FILE_NAME
        program.touch(mode=0o755)
        monkeypatch.setenv("PATH", str(tmp_path))

        # Act
        found = find_program("lookup")

        # Assert
        assert found is not None
        assert found.samefile(program)

    def test_finds_nothing_when_it_is_not_installed(
        self,
        bin_path: Path,
    ) -> None:
        # Act
        found = find_program("lookup")

        # Assert
        assert found is None


class TestRunProgram:
    async def test_returns_its_lines_without_the_empty_ones(
        self,
        home: Path,
    ) -> None:
        # Act
        result = await run("print('first'); print(); print(' second ')")

        # Assert
        assert result == ProgramRun(["first", "second"])

    async def test_a_failure_says_the_last_line_of_its_errors(
        self,
        home: Path,
    ) -> None:
        # Arrange
        code = "import sys; print('found'); sys.exit('warning\\nno route\\n')"

        # Act
        result = await run(code)

        # Assert
        assert result == ProgramRun(["found"], "no route")

    async def test_a_failure_without_errors_says_its_exit_code(
        self,
        home: Path,
    ) -> None:
        # Act
        result = await run("raise SystemExit(3)")

        # Assert
        assert result == ProgramRun([], "exit code 3")

    async def test_keeps_the_lines_of_a_program_that_takes_too_long(
        self,
        home: Path,
    ) -> None:
        # Arrange
        code = "import time; print('found', flush=True); time.sleep(60)"

        # Act
        result = await run(code, max_seconds=2)

        # Assert
        assert result == ProgramRun(["found"], "stopped after 2 seconds")

    async def test_runs_in_its_own_home_folder(self, home: Path) -> None:
        # Arrange
        code = "import os; print(os.getcwd()); print(os.environ['HOME'])"

        # Act
        result = await run(code)

        # Assert
        assert result.lines == [str(home), str(home)]

    async def test_does_not_get_the_variables_of_evint(
        self,
        home: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        monkeypatch.setenv("EVINT_KEY", "secret")
        monkeypatch.setenv("OTHER", "kept")
        code = "import os; print(os.getenv('EVINT_KEY'), os.getenv('OTHER'))"

        # Act
        result = await run(code)

        # Assert
        assert result.lines == ["None kept"]

    async def test_fails_when_it_is_not_installed(self, bin_path: Path) -> None:
        # Act
        with pytest.raises(ToolError) as raised:
            await run("")

        # Assert
        assert "lookup is not installed" in str(raised.value)
