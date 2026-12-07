"""UnjoinedNodes. The nodes a render wrote that joined no node of the file it was written over: each carries no identity,
and no node of the file stands at its place, so it takes none of the words, links or identity the file held, and the
render's result names it for the agent to check (``Rendered.unjoined``).

A render gathers them while it runs (``gathering``), and whatever joins a render's nodes to the file's (``SameNodes``)
notes each one it could not join (``note``); outside a render nothing is gathered.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_GATHERED: ContextVar[list[str] | None] = ContextVar("unjoined_nodes", default=None)


class UnjoinedNodes:
    """The names of the nodes the render running now could not join, in the order it wrote them."""

    @staticmethod
    @contextmanager
    def gathering() -> Iterator[list[str]]:
        """Gather, while the block runs, the name of every node a join notes as unjoined; the list fills as it runs."""
        found: list[str] = []
        token = _GATHERED.set(found)
        try:
            yield found
        finally:
            _GATHERED.reset(token)

    @staticmethod
    def note(name: str) -> None:
        """Note that the node called name joined no node of the file the render writes over; nothing outside a render."""
        found = _GATHERED.get()
        if found is not None and name not in found:
            found.append(name)
