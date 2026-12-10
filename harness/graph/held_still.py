"""HeldStill. Models made from the knowledge graph while it takes no edit, kept to be made once.

Some work reads the graph several times while it is sure the graph does not change in between, such as the renders an
edit makes of each drawing before the graph takes the edit (*DrawnBefore*): each format's render makes the practice's
model from the graph again, and on a large story map that is the larger part of the edit's time. That work holds the
graph still (``held``), and a practice's formats make a model through ``made``, which keeps it, by a key the practice
gives, until the work is done; with nothing held still, ``made`` makes the model each time, since the graph may have
changed since the last one."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Hashable, Iterator

_KEPT: ContextVar[dict[Hashable, Any] | None] = ContextVar("held_still", default=None)


class HeldStill:
    """*HeldStill* keeps what is made from the graph while it is held still."""

    @staticmethod
    @contextmanager
    def held() -> Iterator[None]:
        """Hold the graph still while the block runs: each model made through ``made`` is made once, and forgotten when
        the block ends. A block inside another keeps what the outer one made."""
        if _KEPT.get() is not None:
            yield
            return
        token = _KEPT.set({})
        try:
            yield
        finally:
            _KEPT.reset(token)

    @staticmethod
    def made(key: Hashable, make: Callable[[], Any]) -> Any:
        """What make makes of the graph, made once for key while the graph is held still; made each time otherwise."""
        kept = _KEPT.get()
        if kept is None:
            return make()
        if key not in kept:
            kept[key] = make()
        return kept[key]
