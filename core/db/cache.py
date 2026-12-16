from datetime import UTC, datetime, timedelta

from pydantic import TypeAdapter
from sqlalchemy import delete, select

from config.sections.cache import CacheSettings
from core.db.database import CacheEntry, MemoryEntry, Sessions, params_key
from core.tools.tool import Item, Params, ToolResult
from core.utils.logger import get_logger


logger = get_logger(__name__)

ITEMS = TypeAdapter(list[Item])


class ToolCache:
    """The results of the tools in earlier searches.

    A tool run with the same parameters within max_age_hours is not run
    again: its results come from here. Only runs without errors are kept,
    since a failure may not happen the next time.
    """
    def __init__(self, sessions: Sessions, settings: CacheSettings) -> None:
        self.sessions = sessions
        self.max_age = timedelta(hours=settings.max_age_hours)

    async def find(self, tool_name: str, params: Params) -> ToolResult | None:
        """The results of that run, if it is recent enough."""
        if not self.max_age:
            return None

        oldest = datetime.now(UTC) - self.max_age
        query = select(CacheEntry).where(
            CacheEntry.tool == tool_name,
            CacheEntry.params == params_key(params),
            CacheEntry.ran_at >= oldest,
        )
        async with self.sessions() as session:
            entry = await session.scalar(query)
        if entry is None:
            return None

        logger.info("%s from cache, run at %s", tool_name, entry.ran_at)
        return ToolResult(
            tool=tool_name,
            params=params,
            results=ITEMS.validate_json(entry.results),
        )

    async def save(self, result: ToolResult) -> None:
        """Keep it, unless it failed. It replaces an older run of the same
        parameters, and what the models saw in that one."""
        if not self.max_age or result.error is not None:
            return

        key = params_key(result.params)
        entry = CacheEntry(
            tool=result.tool,
            params=key,
            results=ITEMS.dump_json(result.results).decode(),
            ran_at=datetime.now(UTC),
        )
        old_memory = delete(MemoryEntry).where(
            MemoryEntry.tool == result.tool,
            MemoryEntry.params == key,
        )
        async with self.sessions.begin() as session:
            await session.execute(old_memory)
            await session.merge(entry)
