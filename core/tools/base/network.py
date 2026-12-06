import httpx

from config.sections.tools import NetworkSettings


def build_client(network: NetworkSettings) -> httpx.AsyncClient:
    """The one HTTP client of the tools, so that they all follow [network]."""
    return httpx.AsyncClient(headers={"User-Agent": network.user_agent})


def describe_error(exc: Exception) -> str:
    """A short reason for the model: httpx adds the URL and a link to the
    status code."""
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code}"

    # Some exceptions, such as timeouts, have no message.
    message = str(exc)
    if not message:
        return type(exc).__name__

    return message
