from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from playwright.async_api import Error

from core.exceptions import ToolError
from core.tools.gateways import browser as module
from core.tools.gateways.browser import Browser, find_browser_problem


RESULTS = "https://a.test/results"
CHECK = "https://a.test/check"


class FakePage:
    """A page that goes through these addresses, one per look. Only the
    results are ready."""

    def __init__(self, *urls: str) -> None:
        self.urls = list(urls)
        self.goto = AsyncMock()
        self.bring_to_front = AsyncMock()
        self.evaluate = AsyncMock(return_value=["found"])
        self.is_ready = True

    @property
    def url(self) -> str:
        if len(self.urls) > 1:
            return self.urls.pop(0)
        return self.urls[0]

    def locator(self, selector: str) -> Any:
        return MagicMock(count=AsyncMock(return_value=int(self.is_ready)))

    def is_closed(self) -> bool:
        return False


@pytest.fixture(autouse=True)
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, "POLL_SECONDS", 0.001)


@pytest.fixture
def opened(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """The windows it opened."""
    contexts: list[Any] = []

    async def open_window(self: Browser) -> Any:
        context = MagicMock(pages=[], new_page=AsyncMock(), close=AsyncMock())
        contexts.append(context)
        return context

    monkeypatch.setattr(Browser, "_open", open_window)
    return contexts


async def read(
    browser: Browser,
    page: FakePage,
    monkeypatch: pytest.MonkeyPatch,
    **changes: float,
) -> Any:
    async def get_page(self: Browser) -> Any:
        return page

    monkeypatch.setattr(Browser, "_get_page", get_page)
    seconds = {"timeout_seconds": 5, "check_seconds": 5, "wait_seconds": 0}
    return await browser.read(
        RESULTS,
        "() => 1",
        ready="#results",
        is_check=lambda url: url == CHECK,
        **{**seconds, **changes},
    )


class TestRead:
    async def test_gives_what_the_script_returns(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        page = FakePage(RESULTS)

        # Act
        answer = await read(Browser(), page, monkeypatch)

        # Assert
        assert answer == ["found"]
        page.bring_to_front.assert_not_awaited()

    async def test_waits_for_the_user_to_solve_a_check(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        page = FakePage(CHECK, CHECK, CHECK, RESULTS)

        # Act
        answer = await read(Browser(), page, monkeypatch)

        # Assert
        assert answer == ["found"]
        page.bring_to_front.assert_awaited_once()

    async def test_a_check_nobody_solves_is_a_tool_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        page = FakePage(CHECK)

        # Act
        with pytest.raises(ToolError) as raised:
            await read(Browser(), page, monkeypatch, check_seconds=0.01)

        # Assert
        assert str(raised.value) == "nobody solved the captcha in 0.01 seconds"
        page.evaluate.assert_not_awaited()

    async def test_a_page_that_is_never_ready_is_a_tool_error(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        page = FakePage(RESULTS)
        page.is_ready = False

        # Act
        with pytest.raises(ToolError) as raised:
            await read(Browser(), page, monkeypatch, timeout_seconds=0.01)

        # Assert
        assert "not as expected" in str(raised.value)

    async def test_a_failure_of_the_browser_is_its_first_line(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        page = FakePage(RESULTS)
        page.goto.side_effect = Error("no route\nCall log:\n  - more")

        # Act
        with pytest.raises(ToolError) as raised:
            await read(Browser(), page, monkeypatch)

        # Assert
        assert str(raised.value) == "browser: no route"

    async def test_waits_between_pages(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        slept: list[float] = []

        async def sleep(seconds: float) -> None:
            slept.append(seconds)

        browser = Browser()
        page = FakePage(RESULTS)
        monkeypatch.setattr("asyncio.sleep", sleep)

        # Act
        await read(browser, page, monkeypatch, wait_seconds=60)
        await read(browser, page, monkeypatch, wait_seconds=60)

        # Assert
        [seconds] = slept
        assert 59 < seconds <= 60


class TestFindTarget:
    @pytest.mark.parametrize(
        ("answer", "target"),
        [
            (MagicMock(headers={"location": RESULTS}), RESULTS),
            (MagicMock(headers={}), None),
            (Error("no route"), None),
        ],
        ids=["redirects", "another page", "no answer"],
    )
    async def test_is_where_the_link_goes(
        self,
        opened: list[Any],
        answer: Any,
        target: str | None,
    ) -> None:
        # Arrange
        browser = Browser()
        await browser._get_page()
        opened[0].request.get = AsyncMock(side_effect=[answer])

        # Act
        found = await browser.find_target(
            "https://a.test/link",
            timeout_seconds=5,
        )

        # Assert
        assert found == target
        assert opened[0].request.get.await_args.kwargs["max_redirects"] == 0


class TestWindow:
    async def test_opens_another_after_the_user_closes_it(
        self,
        opened: list[Any],
    ) -> None:
        # Arrange
        browser = Browser()
        await browser._get_page()
        await browser._get_page()
        event, forget = opened[0].on.call_args.args

        # Act
        forget(opened[0])
        await browser._get_page()

        # Assert
        assert event == "close"
        assert len(opened) == 2

    async def test_closes_it_at_the_end(self, opened: list[Any]) -> None:
        # Act
        async with Browser() as browser:
            await browser._get_page()

        # Assert
        opened[0].close.assert_awaited_once()


class TestFindBrowserProblem:
    @pytest.fixture
    def browsers(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """On Linux with a screen, and without Chromium."""
        monkeypatch.setattr(module, "BROWSERS_PATH", tmp_path)
        monkeypatch.setattr("sys.platform", "linux")
        monkeypatch.setenv("DISPLAY", ":0")
        monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
        return tmp_path

    def test_there_is_none_with_chromium_and_a_screen(
        self,
        browsers: Path,
    ) -> None:
        # Arrange
        (browsers / "chromium-1").mkdir()

        # Act
        problem = find_browser_problem()

        # Assert
        assert problem is None

    def test_says_that_chromium_is_missing(self, browsers: Path) -> None:
        # Act
        problem = find_browser_problem()

        # Assert
        assert problem is not None
        assert "not installed" in problem

    def test_says_that_there_is_no_screen(
        self,
        browsers: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        # Arrange
        (browsers / "chromium-1").mkdir()
        monkeypatch.delenv("DISPLAY")

        # Act
        problem = find_browser_problem()

        # Assert
        assert problem is not None
        assert "no screen" in problem
