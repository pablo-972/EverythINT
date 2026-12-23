from types import TracebackType
from typing import Self

import httpx2

from config.sections.tools import NetworkSettings
from core.exceptions import NetworkError


class Network:
    """HTTP gateway shared by every tool.

    All the traffic of the tools leaves through its client, so the [network]
    settings, such as the User-Agent and, later, a proxy or Tor, apply to
    every tool at once. A tool sends its requests with get(), or gives
    client, or proxy_url, to the library it uses. It never opens a
    connection of its own.

    get() raises its failures as NetworkError, with a reason short enough
    for the model.
    """

    def __init__(self, settings: NetworkSettings) -> None:
        headers = {"User-Agent": settings.user_agent}
        # Each request, or the library that sends it, gives its own timeout.
        # Some registries answer RDAP with a redirect to the registrar.
        self._client = httpx2.AsyncClient(
            headers=headers,
            timeout=None,
            follow_redirects=True,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._client.aclose()

    @property
    def client(self) -> httpx2.AsyncClient:
        """For the libraries that take an HTTP client, so that their requests
        go out with these settings too."""
        return self._client

    @property
    def proxy_url(self) -> str | None:
        """For the libraries that open connections that are not HTTP, such as
        whois: they take a proxy, not a client. None until there is one."""
        return None

    async def get(
        self,
        url: str,
        *,
        timeout_seconds: float,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx2.Response:
        try:
            response = await self._client.get(
                url,
                params=params,
                headers=headers,
                timeout=timeout_seconds,
            )
            response.raise_for_status()
        except httpx2.HTTPStatusError as exc:
            code = exc.response.status_code
            raise NetworkError(f"HTTP {code}", status_code=code) from exc
        except httpx2.HTTPError as exc:
            raise NetworkError(describe_failure(exc)) from exc

        return response


def describe_failure(exc: httpx2.HTTPError) -> str:
    """Why a request failed, short enough for the model. Also for the tools
    whose library sends the requests."""
    message = str(exc)
    # Timeouts have no message.
    if not message:
        return type(exc).__name__

    return message
