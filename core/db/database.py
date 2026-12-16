import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from sqlalchemy import DateTime, ForeignKeyConstraint
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from core.tools.tool import Params, sort_lists


Sessions = async_sessionmaker[AsyncSession]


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

    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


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

    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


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
