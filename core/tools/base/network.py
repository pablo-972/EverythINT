import httpx

from config.sections.tools import NetworkSettings


def build_client(network: NetworkSettings) -> httpx.AsyncClient:
    """The one HTTP client of the tools, so that they all follow [network]."""
    return httpx.AsyncClient(headers={"User-Agent": network.user_agent})
