import json
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from config.sections.cache import CacheSettings
from core.db.database import CacheEntry, MemoryEntry, Sessions, params_key
from core.tools.contract.models import ToolResult


class Recollection(BaseModel):
    """A result of the cache, and what a model saw in it the last time."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    result: ToolResult
    ran_at: datetime
    request: str = ""
    """What that model was looking for."""

    seen: str = ""


class Memory:
    """What the models saw in the results of the tools.

    Each entry belongs to a result of the cache, and goes with it when it is
    replaced: what a model saw is only kept next to the fact it was about.
    """

    def __init__(self, sessions: Sessions, settings: CacheSettings) -> None:
        self.sessions = sessions
        self.max_age = timedelta(hours=settings.max_age_hours)

    async def recall(self, name: str) -> list[Recollection]:
        """The results of the cache that took that name as a parameter, the
        newest first, each with what a model saw in it."""
        if not self.max_age:
            return []

        oldest = datetime.now(UTC) - self.max_age
        # Between quotes, as in the JSON of the parameters, so that
        # www.example.com is not taken for example.com.
        as_param = json.dumps(name)
        query = (
            select(CacheEntry)
            .where(
                CacheEntry.params.contains(as_param, autoescape=True),
                CacheEntry.ran_at >= oldest,
            )
            .order_by(CacheEntry.ran_at.desc())
            .options(selectinload(CacheEntry.memories))
        )
        async with self.sessions() as session:
            entries = await session.scalars(query)
            return [_recollect(entry) for entry in entries]

    async def remember(
        self,
        result: ToolResult,
        *,
        request: str,
        model: str,
        seen: str,
        leads: list[str],
    ) -> None:
        """Keep what the model saw, if its result is in the cache. A run
        that is not kept there may have an older one, which is not what the
        model saw."""
        if not self.max_age or result.error is not None:
            return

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


def _recollect(entry: CacheEntry) -> Recollection:
    if not entry.memories:
        return Recollection(result=entry.to_result(), ran_at=entry.ran_at)

    last = entry.memories[0]
    return Recollection(
        result=entry.to_result(),
        ran_at=entry.ran_at,
        request=last.request,
        seen=last.seen,
    )
