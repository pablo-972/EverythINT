from core.utils.lists import sort_lists, unique


class TestUnique:
    def test_keeps_the_first_of_each_value_in_order(self) -> None:
        # Arrange
        values = ["b", "a", "b", "c", "a"]

        # Act
        result = unique(values)

        # Assert
        assert result == ["b", "a", "c"]

    def test_takes_a_generator(self) -> None:
        # Arrange
        values = (number % 2 for number in range(4))

        # Act
        result = unique(values)

        # Assert
        assert result == [0, 1]


class TestSortLists:
    def test_sorts_the_lists_and_keeps_the_rest(self) -> None:
        # Arrange
        params = {"names": ["b", "a"], "limit": 3}

        # Act
        result = sort_lists(params)

        # Assert
        assert result == {"names": ["a", "b"], "limit": 3}
        assert params["names"] == ["b", "a"]
