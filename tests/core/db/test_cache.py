from datetime import UTC, datetime, timedelta

from config.sections.cache import CacheSettings
from core.db.cache import ToolCache
from core.db.database import CacheEntry, Sessions
from core.db.memory import Memory
from tests.support.builders import make_item, make_result


ONE_DAY = CacheSettings(max_age_hours=24)
OFF = CacheSettings(max_age_hours=0)


class TestToolCache:
    async def test_finds_a_result_with_its_parameters_in_any_order(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        cache = ToolCache(sessions, ONE_DAY)
        await cache.save(make_result(make_item(), params={"names": ["b", "a"]}))

        # Act
        found = await cache.find("lookup", {"names": ["a", "b"]})

        # Assert
        assert found is not None
        assert found.results == [make_item()]

    async def test_does_not_find_other_parameters(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        cache = ToolCache(sessions, ONE_DAY)
        await cache.save(make_result(params={"names": ["a"]}))

        # Act
        found = await cache.find("lookup", {"names": ["b"]})

        # Assert
        assert found is None

    async def test_does_not_find_an_old_result(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        result = make_result()
        entry = CacheEntry.from_result(result)
        entry.ran_at = datetime.now(UTC) - timedelta(hours=25)
        async with sessions.begin() as session:
            session.add(entry)

        # Act
        found = await ToolCache(sessions, ONE_DAY).find("lookup", result.params)

        # Assert
        assert found is None

    async def test_does_not_keep_a_failed_run(self, sessions: Sessions) -> None:
        # Arrange
        cache = ToolCache(sessions, ONE_DAY)
        result = make_result(error="timeout")

        # Act
        await cache.save(result)

        # Assert
        assert await cache.find("lookup", result.params) is None

    async def test_keeps_nothing_when_it_is_off(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        result = make_result()

        # Act
        await ToolCache(sessions, OFF).save(result)

        # Assert
        found = await ToolCache(sessions, ONE_DAY).find("lookup", result.params)
        assert found is None

    async def test_a_new_run_forgets_what_was_seen_in_the_old_one(
        self,
        sessions: Sessions,
    ) -> None:
        # Arrange
        cache = ToolCache(sessions, ONE_DAY)
        memory = Memory(sessions, ONE_DAY)
        await cache.save(make_result(make_item("old")))
        await memory.remember(
            make_result(make_item("old")),
            request="ip",
            model="m",
            seen="the old one",
            leads=[],
        )

        # Act
        await cache.save(make_result(make_item("new")))

        # Assert
        recalled = await memory.recall("example.com")
        assert [memory.seen for memory in recalled] == [""]
        assert recalled[0].result.results == [make_item("new")]
