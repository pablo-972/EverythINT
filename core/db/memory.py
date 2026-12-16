import json
from datetime import UTC, datetime

from core.db.database import CacheEntry, MemoryEntry, Sessions, params_key
from core.tools.tool import ToolResult


class Memory:
    """What the models saw in the results of the tools.

    Each entry belongs to a result of the cache, and goes with it when it is
    replaced: what a model saw is only kept next to the fact it was about.
    """
    def __init__(self, sessions: Sessions) -> None:
        self.sessions = sessions

    async def remember(
        self,
        result: ToolResult,
        *,
        request: str,
        model: str,
        seen: str,
        leads: list[str],
    ) -> None:
        """Keep what the model saw, if its result is in the cache."""
        key = params_key(result.params)
        entry = MemoryEntry(
            tool=result.tool,
            params=key,
            request=request,
            model=model,
            seen=seen,
            leads=json.dumps(leads),
            seen_at=datetime.now(UTC),
        )
        async with self.sessions.begin() as session:
            cached = await session.get(CacheEntry, (result.tool, key))
            if cached is not None:
                session.add(entry)
