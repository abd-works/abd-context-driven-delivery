"""Whether two names of a member are one name, each written in the case of its own language."""

from harness.annotations.name import Name


def is_one_name(name: str, other: str) -> bool:
    """Whether name and other call one member: the same words, whichever case a language joins them in, such as
    ``order_id`` in Python and ``orderId`` on a card. A name kept private by what it begins with is its own."""
    return _private_mark(name) == _private_mark(other) and "".join(Name(name).words) == "".join(Name(other).words)


def _private_mark(name: str) -> str:
    return name[: len(name) - len(name.lstrip("_#"))]
