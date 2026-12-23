from core.tools.contract.models import sort_lists


class TestSortLists:
    def test_sorts_the_lists_and_keeps_the_rest(self) -> None:
        # Arrange
        params = {"names": ["b", "a"], "limit": 3}

        # Act
        result = sort_lists(params)

        # Assert
        assert result == {"names": ["a", "b"], "limit": 3}
        assert params["names"] == ["b", "a"]
