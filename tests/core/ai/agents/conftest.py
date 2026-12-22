from typing import Any
from unittest.mock import create_autospec

import pytest

from core.db.memory import Memory
from core.tools.runner import ToolRunner
from tests.support.builders import make_item, make_result


@pytest.fixture
def tools() -> Any:
    """Every tool finds www.example.com, whatever its parameters."""
    mock = create_autospec(ToolRunner, instance=True)
    mock.run.side_effect = lambda tool, params: make_result(
        make_item("www.example.com", type_="subdomain"),
        tool=tool.name,
        params=params,
    )
    return mock


@pytest.fixture
def memory() -> Any:
    """Without anything to remember."""
    mock = create_autospec(Memory, instance=True)
    mock.recall.return_value = []
    return mock
