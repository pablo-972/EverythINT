import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from pydantic import TypeAdapter
from sqlalchemy import DateTime, Dialect, ForeignKeyConstraint, TypeDecorator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from core.models.results import Item, Params, ToolResult
from core.utils.lists import sort_lists


Sessions = async_sessionmaker[AsyncSession]

_ITEMS = TypeAdapter(list[Item])


class UTCDateTime(TypeDecorator[datetime]):
    """A time that always comes back in UTC: SQLite keeps it without its
    zone."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(
        self,
        value: datetime | None,
        dialect: Dialect,
    ) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)


class Base(DeclarativeBase):
    """Every table of EvINT."""


class CacheEntry(Base):
    """A run of a tool that did not fail: a fact, written by the code."""

    __tablename__ = "cache"

    tool: Mapped[str] = mapped_column(primary_key=True)
    params: Mapped[str] = mapped_column(primary_key=True)
    """From params_key()."""

    results: Mapped[str]
    """The items, as JSON."""

    ran_at: Mapped[datetime] = mapped_column(UTCDateTime)
    memories: Mapped[list["MemoryEntry"]] = relationship(
        order_by="desc(MemoryEntry.seen_at)",
        viewonly=True,
    )
    """What the models saw in it, the newest first."""

    @classmethod
    def from_result(cls, result: ToolResult) -> "CacheEntry":
        return cls(
            tool=result.tool,
            params=params_key(result.params),
            results=_ITEMS.dump_json(result.results).decode(),
            ran_at=datetime.now(UTC),
        )

    def to_result(self) -> ToolResult:
        """The result it keeps, with the parameters sorted."""
        return ToolResult(
            tool=self.tool,
            params=json.loads(self.params),
            results=_ITEMS.validate_json(self.results),
        )


class MemoryEntry(Base):
    """What a model saw in a run of the cache: its own words, never a
    fact."""

    __tablename__ = "memory"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tool", "params"],
            ["cache.tool", "cache.params"],
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tool: Mapped[str]
    params: Mapped[str]
    request: Mapped[str]
    """What the agent was looking for: what it saw is only about that."""

    model: Mapped[str]
    seen: Mapped[str]
    leads: Mapped[str]
    """The names it wanted to follow, as JSON."""

    seen_at: Mapped[datetime] = mapped_column(UTCDateTime)


@asynccontextmanager
async def open_db(path: Path) -> AsyncIterator[Sessions]:
    """Sessions on the database, with its tables created. It is closed at
    the end."""
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        yield async_sessionmaker(engine)
    finally:
        await engine.dispose()


def params_key(params: Params) -> str:
    """The same text for the same parameters, in any order."""
    return json.dumps(sort_lists(params), sort_keys=True)
