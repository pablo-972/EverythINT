from types import TracebackType
from typing import Self

import httpx

from config.sections.tools import NetworkSettings
from core.exceptions import NetworkError


class Network:
    """HTTP gateway shared by every tool.

    Every request of the tools goes through this class, so the [network]
    settings, such as the User-Agent and, later, a proxy or Tor, apply to
    all of them. A tool must never open its own connection nor use the SDK
    of a service, or its traffic would leave outside these settings.
    Failures are raised as NetworkError, with a reason short enough for the
    model.
    """
    def __init__(self, settings: NetworkSettings) -> None:
        headers = {"User-Agent": settings.user_agent}
        self._client = httpx.AsyncClient(headers=headers)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._client.aclose()

    async def get(
        self,
        url: str,
        *,
        timeout_seconds: float,
        params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        try:
            response = await self._client.get(
                url,
                params=params,
                headers=headers,
                timeout=timeout_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            raise NetworkError(f"HTTP {code}", status_code=code) from exc
        except httpx.HTTPError as exc:
            # Timeouts have no message.
            message = str(exc)
            if not message:
                message = type(exc).__name__
            raise NetworkError(message) from exc

        return response
