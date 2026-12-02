from abc import ABC, abstractmethod
from collections.abc import Sequence

import httpx
from pydantic import BaseModel

from config.sections.tools import ToolsSettings


class Tool(ABC):
    """Talks to one service and returns what it knows about a query. It only
    reads: a tool never changes anything on the other side."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        settings: ToolsSettings,
    ) -> None:
        self._client = client
        self._settings = settings

    @abstractmethod
    async def search(self, query: str) -> Sequence[BaseModel]:
        """Raises ToolError if the service gives no usable answer."""
