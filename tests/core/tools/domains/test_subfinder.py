import json
from typing import Any
from unittest.mock import AsyncMock, create_autospec

import pytest
from pydantic import ValidationError

from config.sections.tools import SubfinderSettings
from core.exceptions import ToolError
from core.tools.contract.models import Item, Params
from core.tools.domains.subfinder import subfinder
from core.tools.gateways.network import Network
from core.tools.gateways.program import ProgramRun


SETTINGS = SubfinderSettings(timeout_seconds=30, max_seconds=180)


def make_params(**changes: Any) -> Params:
    params: Params = {
        "domain": "example.com",
        "all_sources": False,
        "recursive": False,
        "exclude_sources": [],
        "words": [],
    }
    return {**params, **changes}


def found(*names: str, error: str | None = None) -> ProgramRun:
    """What subfinder writes: a line of JSON per name."""
    lines = [json.dumps({"host": name, "source": "crtsh"}) for name in names]
    return ProgramRun(lines, error)


@pytest.fixture
def program(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    """In place of subfinder, which finds nothing."""
    mock = AsyncMock(return_value=found())
    monkeypatch.setattr("core.tools.domains.subfinder.run_program", mock)
    return mock


@pytest.fixture
def network() -> Any:
    mock = create_autospec(Network, instance=True)
    mock.proxy_url = None
    return mock


async def run(network: Any, **changes: Any) -> list[Item]:
    return await subfinder.function(network, SETTINGS, **make_params(**changes))


class TestSubfinder:
    async def test_finds_the_subdomains_once_and_sorted(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        program.return_value = found(
            "www.example.com",
            "*.A.example.com",
            "a.example.com",
        )

        # Act
        items = await run(network)

        # Assert
        assert [(item.name, item.type, item.value) for item in items] == [
            ("example.com", "subdomain", "a.example.com"),
            ("example.com", "subdomain", "www.example.com"),
        ]

    @pytest.mark.parametrize(
        "name",
        ["example.com", "www.example.net", "badexample.com", "a b.example.com"],
    )
    async def test_leaves_out_what_is_not_a_subdomain(
        self,
        program: AsyncMock,
        network: Any,
        name: str,
    ) -> None:
        # Arrange
        program.return_value = found(name)

        # Act
        items = await run(network)

        # Assert
        assert items == []

    async def test_skips_a_line_that_is_not_json(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        lines = ["[WRN] no key", '{"host": "www.example.com"}']
        program.return_value = ProgramRun(lines)

        # Act
        items = await run(network)

        # Assert
        assert [item.value for item in items] == ["www.example.com"]

    async def test_keeps_the_names_with_a_word_before_the_domain(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        program.return_value = found("www.mailer.com", "mail2.mailer.com")

        # Act
        items = await run(network, domain="mailer.com", words=["mail", "vpn"])

        # Assert
        assert [item.value for item in items] == ["mail2.mailer.com"]

    async def test_a_failure_keeps_the_names_found_before(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        program.return_value = found("www.example.com", error="stopped")

        # Act
        with pytest.raises(ToolError) as raised:
            await run(network)

        # Assert
        assert str(raised.value) == "stopped"
        assert [item.value for item in raised.value.results] == [
            "www.example.com",
        ]

    async def test_runs_it_with_the_limits_of_its_settings(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Act
        await run(network)

        # Assert
        program.assert_awaited_once_with(
            "subfinder",
            ["-d=example.com", "-oJ", "-silent", "-nc", "-duc", "-timeout=30"],
            max_seconds=180,
        )

    @pytest.mark.parametrize(
        ("changes", "flag"),
        [
            ({"all_sources": True}, "-all"),
            ({"recursive": True}, "-recursive"),
            ({"exclude_sources": ["crtsh", "thc", "crtsh"]}, "-es=crtsh,thc"),
        ],
    )
    async def test_turns_a_parameter_into_its_flag(
        self,
        program: AsyncMock,
        network: Any,
        changes: Params,
        flag: str,
    ) -> None:
        # Act
        await run(network, **changes)

        # Assert
        args = program.await_args_list[0].args[1]
        assert args[-1] == flag

    async def test_goes_through_the_proxy_of_the_network(
        self,
        program: AsyncMock,
        network: Any,
    ) -> None:
        # Arrange
        network.proxy_url = "socks5://127.0.0.1:9050"

        # Act
        await run(network)

        # Assert
        args = program.await_args_list[0].args[1]
        assert args[-1] == "-proxy=socks5://127.0.0.1:9050"


class TestParams:
    def test_cleans_the_words(self) -> None:
        # Act
        params = subfinder.params(**make_params(words=[" Mail "]))

        # Assert
        assert params.model_dump()["words"] == ["mail"]

    @pytest.mark.parametrize(
        "changes",
        [
            {"words": ["../names.txt"]},
            {"words": [""]},
            {"exclude_sources": ["shodan"]},
        ],
        ids=["a path", "an empty word", "a source that needs a key"],
    )
    def test_rejects_what_subfinder_must_not_get(self, changes: Params) -> None:
        # Act
        with pytest.raises(ValidationError) as raised:
            subfinder.params(**make_params(**changes))

        # Assert
        assert raised.value.error_count() == 1
