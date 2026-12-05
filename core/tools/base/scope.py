from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, get_args, get_origin

from pydantic.fields import FieldInfo


@dataclass(frozen=True)
class InScope:
    """Marks a parameter type whose values must stay inside the target, such
    as a domain: Annotated[str, InScope(is_in_domain)]."""
    check: Callable[[str, str], bool]


def find_scope(field: FieldInfo) -> tuple[InScope | None, bool]:
    """Its InScope, and whether the parameter is a list of them."""
    for item in field.metadata:
        if isinstance(item, InScope):
            return item, False

    if get_origin(field.annotation) is list:
        value_type = get_args(field.annotation)[0]
        if get_origin(value_type) is Annotated:
            for item in value_type.__metadata__:
                if isinstance(item, InScope):
                    return item, True

    return None, False
