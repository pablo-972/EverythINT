from datetime import UTC, datetime

from core.db.database import CacheEntry, Sessions, params_key
from tests.support.builders import make_item, make_result


class TestParamsKey:
    def test_is_the_same_in_any_order(self) -> None:
        # Arrange
        first = {"names": ["a", "b"], "types": ["A"]}
        second = {"types": ["A"], "names": ["b", "a"]}

        # Act
        keys = {params_key(first), params_key(second)}

        # Assert
        assert len(keys) == 1


class TestCacheEntry:
    def test_gives_back_the_result_it_keeps(self) -> None:
        # Arrange
        result = make_result(make_item("192.0.2.1"), make_item("192.0.2.2"))

        # Act
        restored = CacheEntry.from_result(result).to_result()

        # Assert
        assert restored == result

    async def test_its_time_comes_back_in_utc(self, sessions: Sessions) -> None:
        # Arrange
        ran_at = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
        entry = CacheEntry(tool="t", params="{}", results="[]", ran_at=ran_at)
        async with sessions.begin() as session:
            session.add(entry)

        # Act
        async with sessions() as session:
            stored = await session.get(CacheEntry, ("t", "{}"))

        # Assert
        assert stored is not None
        assert stored.ran_at == ran_at
        assert stored.ran_at.tzinfo is UTC
