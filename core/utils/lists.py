from collections.abc import Hashable, Iterable


def unique[T: Hashable](values: Iterable[T]) -> list[T]:
    """Without repeated values, in their order."""
    return list(dict.fromkeys(values))
