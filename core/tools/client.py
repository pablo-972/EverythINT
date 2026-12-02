import asyncio
from collections.abc import Collection, Mapping

import httpx
from socksio.exceptions import SOCKSError

from config.project import HTTP_RETRY_DELAY
from config.sections.tools import NetworkSettings
from core.exceptions import ToolError
from core.utils.logger import get_logger


logger = get_logger(__name__)


def build_client(network: NetworkSettings) -> httpx.AsyncClient:
    """The HTTP client of every tool, so all their traffic follows [network],
    Tor included."""
    return httpx.AsyncClient(
        headers={"User-Agent": network.user_agent},
        timeout=network.timeout_seconds,
        proxy=network.tor.proxy_url if network.tor.enabled else None,
    )


async def fetch(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: Mapping[str, str],
    timeout_seconds: float,
    retries: int,
    retry_codes: Collection[int] = (),
) -> httpx.Response:
    """GET a URL. Tries again, waiting longer each time, when the service does
    not answer, is overloaded or gives one of retry_codes. Raises ToolError
    after the last try."""
    attempts = retries + 1
    error = ""

    for attempt in range(1, attempts + 1):
        if attempt > 1:
            await asyncio.sleep(HTTP_RETRY_DELAY * 2 ** (attempt - 2))

        try:
            # The timeout of httpx is per read: this one is for everything.
            async with asyncio.timeout(timeout_seconds):
                response = await client.get(
                    url,
                    params=params,
                    timeout=timeout_seconds,
                )
        except (TimeoutError, httpx.TimeoutException):
            error = f"no answer in {timeout_seconds:g} seconds"
        except (httpx.RequestError, SOCKSError) as exc:
            # httpx lets the errors of a broken Tor proxy through as they are.
            error = str(exc) or type(exc).__name__
        else:
            if response.is_success:
                return response

            error = f"HTTP {response.status_code}"
            if not (
                _is_temporary(response) or response.status_code in retry_codes
            ):
                break

        logger.warning("%s: %s (try %d of %d)", url, error, attempt, attempts)

    raise ToolError(f"{url} failed: {error}")


def _is_temporary(response: httpx.Response) -> bool:
    return (
        response.is_server_error
        or response.status_code == httpx.codes.TOO_MANY_REQUESTS
    )
