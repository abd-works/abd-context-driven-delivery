"""RewrittenLines. The lines of the file a render was written over that the render wrote again in other words: the line
that heads a node a person renamed in another format, such as a story card renamed in a drawing, whose node the render
writes at the same place under its new name. A rename is a move of that node to its new path, so its old line is no
part of what only the file held, and the save does not keep it apart (``Rendered.rewritten``).

A render gathers them while it runs (``gathering``), and whatever joins a render's nodes to the file's notes each line
it wrote again (``note``); outside a render nothing is gathered.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_GATHERED: ContextVar[list[str] | None] = ContextVar("rewritten_lines", default=None)


class RewrittenLines:
    """The lines of the file the render running now wrote again in other words, in the order it wrote them."""

    @staticmethod
    @contextmanager
    def gathering() -> Iterator[list[str]]:
        """Gather, while the block runs, every line a join notes as written again; the list fills as it runs."""
        found: list[str] = []
        token = _GATHERED.set(found)
        try:
            yield found
        finally:
            _GATHERED.reset(token)

    @staticmethod
    def note(line: str) -> None:
        """Note that the render wrote line, of the file it writes over, again in other words; nothing outside a render."""
        found = _GATHERED.get()
        if found is not None and line.strip() and line.strip() not in found:
            found.append(line.strip())
