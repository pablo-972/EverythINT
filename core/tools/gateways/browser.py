import asyncio
import os
import sys
import time
from collections.abc import Awaitable, Callable
from types import TracebackType
from typing import Any, Self

from playwright.async_api import (
    BrowserContext,
    Error,
    Page,
    Playwright,
    async_playwright,
)

from config.paths import BROWSERS_PATH, TOOLS_PATH
from core.exceptions import ToolError
from core.tools.gateways.program import copy_environment
from core.utils.logger import get_logger


logger = get_logger(__name__)

# Its cookies and settings: a check that was passed is not asked again at
# once. It is not the profile of any browser of the user.
PROFILE_PATH = TOOLS_PATH / "chromium"

# Between looks at a page that is not ready.
POLL_SECONDS = 0.5


class Browser:
    """Chromium with a window, shared by the tools that need a real page.

    It opens with the first page and closes at the end of the search. When a
    page asks whether a person is there, such as a captcha, the user solves
    it in the window: the code only waits, and never tries to get past it.
    """

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None
        self._last_read: float | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._context is not None:
            await self._context.close()
        if self._playwright is not None:
            await self._playwright.stop()

    async def read(
        self,
        url: str,
        script: str,
        *,
        ready: str,
        is_check: Callable[[str], bool],
        timeout_seconds: float,
        check_seconds: float,
        wait_seconds: float,
    ) -> Any:
        """What the script returns in that page, once something matches the
        selector ready.

        is_check says, by its address, whether a page asks for a person: the
        user has check_seconds to solve it. wait_seconds go by between one
        page and the next.
        """
        await self._wait_turn(wait_seconds)
        try:
            page = await self._get_page()
            await page.goto(
                url,
                timeout=timeout_seconds * 1000,
                wait_until="domcontentloaded",
            )
            await _wait_ready(
                page,
                ready,
                is_check,
                timeout_seconds=timeout_seconds,
                check_seconds=check_seconds,
            )
            return await page.evaluate(script)
        except Error as exc:
            raise ToolError(f"browser: {_first_line(exc)}") from exc
        finally:
            self._last_read = time.monotonic()

    async def find_target(
        self,
        link: str,
        *,
        timeout_seconds: float,
    ) -> str | None:
        """The address that a link of the page redirects to, without opening
        it: only the site of the link is asked. None if it does not say."""
        if self._context is None:
            return None

        try:
            answer = await self._context.request.get(
                link,
                max_redirects=0,
                timeout=timeout_seconds * 1000,
            )
        except Error as exc:
            logger.warning("no target of a link: %s", _first_line(exc))
            return None

        return answer.headers.get("location")

    async def _wait_turn(self, wait_seconds: float) -> None:
        if self._last_read is None:
            return

        left = self._last_read + wait_seconds - time.monotonic()
        if left > 0:
            await asyncio.sleep(left)

    async def _get_page(self) -> Page:
        """The page of the window, or a new one if the user closed it."""
        if self._context is None:
            self._context = await self._open()
            self._context.on("close", self._forget)

        if self._context.pages:
            return self._context.pages[0]

        return await self._context.new_page()

    async def _open(self) -> BrowserContext:
        # Where setup/ puts it. Playwright only reads it from here.
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(BROWSERS_PATH)
        if self._playwright is None:
            self._playwright = await async_playwright().start()

        PROFILE_PATH.mkdir(parents=True, exist_ok=True)
        return await self._playwright.chromium.launch_persistent_context(
            PROFILE_PATH,
            headless=False,
            no_viewport=True,
            # A copy: Playwright asks for a dict with wider types.
            env={**copy_environment()},
        )

    def _forget(self, context: BrowserContext) -> None:
        """The user closed the window: the next page opens another."""
        self._context = None


def find_browser_problem() -> str | None:
    """Why there can be no browser here, or None if there can."""
    if not any(BROWSERS_PATH.glob("chromium-*")):
        return "Chromium is not installed: run setup/install.sh"

    # In Docker, or through SSH, nobody could see the window.
    if sys.platform == "linux":
        env = os.environ
        if not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
            return "there is no screen for the window of Chromium"

    return None


async def _wait_ready(
    page: Page,
    ready: str,
    is_check: Callable[[str], bool],
    *,
    timeout_seconds: float,
    check_seconds: float,
) -> None:
    """Until the page is ready. It may move to a check, and from it to
    another, so its address is looked at every time."""

    async def is_settled() -> bool:
        return is_check(page.url) or await _has(page, ready)

    async def is_solved() -> bool:
        return not is_check(page.url)

    while True:
        if not await _wait_until(is_settled, timeout_seconds):
            raise ToolError(
                f"the page was not as expected in {timeout_seconds:g} seconds",
            )
        if not is_check(page.url):
            return

        logger.warning(
            "the page asks for a person: solve it in the window of Chromium, "
            "you have %g seconds",
            check_seconds,
        )
        await page.bring_to_front()
        if not await _wait_until(is_solved, check_seconds):
            raise ToolError(
                f"nobody solved the captcha in {check_seconds:g} seconds",
            )
        logger.info("solved: the search goes on")


async def _wait_until(
    condition: Callable[[], Awaitable[bool]],
    seconds: float,
) -> bool:
    """Whether it was true before those seconds."""
    deadline = time.monotonic() + seconds
    while not await condition():
        if time.monotonic() >= deadline:
            return False
        await asyncio.sleep(POLL_SECONDS)

    return True


async def _has(page: Page, selector: str) -> bool:
    try:
        return await page.locator(selector).count() > 0
    except Error:
        # It is moving to another page. If it was closed, it is a failure.
        if page.is_closed():
            raise
        return False


def _first_line(exc: Error) -> str:
    """Why it failed: the next lines are the log of Playwright."""
    return exc.message.splitlines()[0]
