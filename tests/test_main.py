import pytest

from main import main
from tests.conftest import ConfigWriter


def test_config_errors_exit_with_an_error_line(
    write_config: ConfigWriter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_config("[investigation]\nmax_dept = 5\n")
    monkeypatch.setattr("sys.argv", ["evint", "config", "check"])

    with pytest.raises(SystemExit) as exit_info:
        main()

    assert str(exit_info.value.code).startswith("error: invalid configuration")
