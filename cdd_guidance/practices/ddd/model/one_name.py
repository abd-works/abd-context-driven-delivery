"""Whether two names of a member are one name, each written in the case of its own language."""

from itertools import combinations
from typing import Any

from harness.annotations.name import Name


def is_one_name(name: str, other: str) -> bool:
    """Whether name and other call one member: the same words, whichever case a language joins them in, such as
    ``order_id`` in Python and ``orderId`` on a card. A name kept private by what it begins with is its own."""
    return _private_mark(name) == _private_mark(other) and "".join(Name(name).words) == "".join(Name(other).words)


def named_twice(members: list[Any]) -> tuple[Any, Any] | None:
    """The first two of members of one name (``is_one_name``); none when each has its own."""
    return next(((one, other) for one, other in combinations(members, 2) if is_one_name(one.name, other.name)), None)


def _private_mark(name: str) -> str:
    return name[: len(name) - len(name.lstrip("_#"))]
