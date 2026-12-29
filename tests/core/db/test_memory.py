from datetime import UTC, datetime, timedelta

from config.sections.cache import CacheSettings
from core.db.cache import ToolCache
from core.db.database import CacheEntry, Sessions
from core.db.memory import Memory
from core.models.findings import Finding
from core.models.results import ToolResult
from tests.support.builders import make_result


ONE_DAY = CacheSettings(max_age_hours=24)
OFF = CacheSettings(max_age_hours=0)


async def remember(memory: Memory, result: ToolResult, seen: str) -> None:
    finding = Finding(result=result, request="ip", seen=seen, leads=["a.com"])
    await memory.remember(finding, model="m")


async def store(sessions: Sessions, result: ToolResult, hours: int) -> None:
    """Keep a result that ran that many hours ago."""
    entry = CacheEntry.from_result(result)
    entry.ran_at = datetime.now(UTC) - timedelta(hours=hours)
    async with sessions.begin() as session:
        session.add(entry)


class TestRecall:
    async def test_gives_the_last_thing_seen_in_a_result(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        memory = Memory(sessions, ONE_DAY)
        result = make_result()
        await ToolCache(sessions, ONE_DAY).save(result)
        await remember(memory, result, "first")
        await remember(memory, result, "last")

        # Act
        recalled = await memory.recall("example.com")

        # Assert
        assert [finding.seen for finding in recalled] == ["last"]
        assert recalled[0].request == "ip"
        assert recalled[0].leads == ["a.com"]
        assert recalled[0].is_remembered

    async def test_does_not_take_a_subdomain_for_its_domain(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        result = make_result(params={"names": ["www.example.com"]})
        await store(sessions, result, hours=1)

        # Act
        recalled = await Memory(sessions, ONE_DAY).recall("example.com")

        # Assert
        assert recalled == []

    async def test_gives_the_newest_first_without_the_old_ones(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        await store(sessions, make_result(tool="older"), hours=3)
        await store(sessions, make_result(tool="newer"), hours=1)
        await store(sessions, make_result(tool="expired"), hours=25)

        # Act
        recalled = await Memory(sessions, ONE_DAY).recall("example.com")

        # Assert
        tools = [finding.result.tool for finding in recalled]
        assert tools == ["newer", "older"]

    async def test_gives_nothing_when_it_is_off(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        await store(sessions, make_result(), hours=1)

        # Act
        recalled = await Memory(sessions, OFF).recall("example.com")

        # Assert
        assert recalled == []


class TestRemember:
    async def test_ignores_a_result_that_is_not_in_the_cache(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        memory = Memory(sessions, ONE_DAY)

        # Act
        await remember(memory, make_result(), "something")

        # Assert
        assert await memory.recall("example.com") == []

    async def test_does_not_tie_a_failed_run_to_an_older_one(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        memory = Memory(sessions, ONE_DAY)
        await store(sessions, make_result(), hours=1)

        # Act
        await remember(memory, make_result(error="timeout"), "it failed")

        # Assert
        recalled = await memory.recall("example.com")
        assert [finding.seen for finding in recalled] == [""]

    async def test_does_not_tie_a_run_without_cache_to_an_older_one(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        await store(sessions, make_result(), hours=1)

        # Act
        await remember(Memory(sessions, OFF), make_result(), "another run")

        # Assert
        recalled = await Memory(sessions, ONE_DAY).recall("example.com")
        assert [finding.seen for finding in recalled] == [""]
