"""An attempt a spec makes once, in its before.all, so its examples read what the attempt answered or raised instead of
each making it again."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


def attempted(call: Callable[[], Any]) -> Any:
    """What call answers, or the error it raises."""
    try:
        return call()
    except Exception as refused:  # noqa: BLE001 - the examples name the error they expect
        return refused


def raised(answer: Any) -> Callable[[], None]:
    """What an attempt answered, as a callable raise_error reads: it raises again the error the attempt raised, and
    raises nothing for an attempt that answered."""

    def again() -> None:
        if isinstance(answer, Exception):
            raise answer

    return again
