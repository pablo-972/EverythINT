from core.utils.lists import unique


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
