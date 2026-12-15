"""TextsWaiting. The text a file waits to be written with, which whoever reads the file gets before it is on disk."""

from __future__ import annotations

import io
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from weakref import WeakSet


class TextsWaiting(ABC):
    """The texts the files of one graph wait to be written with (*FilesWaiting* of harness/graph), which every read of
    such a file gets in place of what the disk holds (``text_waiting``)."""

    def __init__(self) -> None:
        _EVERY_GRAPHS.add(self)

    @abstractmethod
    def text_of(self, path: Path) -> str | None:
        """The whole text the file at path waits to be written with; none for one that does not wait."""

    @contextmanager
    def read_here(self) -> Iterator[None]:
        """Have the reads this thread makes while the block runs get the texts of this graph's files alone: another
        session's graph of the same folder may wait with a text of its own for one."""
        token = _READING.set(self)
        try:
            yield
        finally:
            _READING.reset(token)


_READING: ContextVar[TextsWaiting | None] = ContextVar("harness_graph_texts_waiting", default=None)
_EVERY_GRAPHS: WeakSet[TextsWaiting] = WeakSet()


def text_waiting(path: Path) -> str | None:
    """The whole text the file at path waits to be written with, for the graph reading on this thread, or for any when
    none does (*TextsWaiting*); none for a file that does not wait."""
    reading = _READING.get()
    for graph in [reading] if reading is not None else list(_EVERY_GRAPHS):
        text = graph.text_of(path)
        if text is not None:
            return text
    return None


def mark_waiting(path: Path) -> int:
    """What a reader that keeps a file by its time and size keeps beside them, since neither changes as the file comes to
    wait, or waits with another text: 0 for a file that does not wait."""
    waiting = text_waiting(path)
    return 0 if waiting is None else hash(waiting) or 1


def read_as_text(waiting: str, encoding: str = "utf-8", errors: str = "strict") -> str:
    """waiting as ``Path.read_text`` reads a file that holds it: each line ending one new line, and bytes encoding does
    not take as errors says."""
    return io.StringIO(waiting.encode("utf-8", "surrogateescape").decode(encoding, errors), newline=None).read()
