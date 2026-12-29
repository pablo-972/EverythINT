from collections.abc import Hashable, Iterable
from typing import Any


def unique[T: Hashable](values: Iterable[T]) -> list[T]:
    """Without repeated values, in their order."""
    return list(dict.fromkeys(values))


def sort_lists(params: dict[str, Any]) -> dict[str, Any]:
    """The same params, with their lists sorted, so that the order does not
    count."""
    sorted_params = {}
    for key, value in params.items():
        if isinstance(value, list):
            sorted_params[key] = sorted(value)
        else:
            sorted_params[key] = value

    return sorted_params
