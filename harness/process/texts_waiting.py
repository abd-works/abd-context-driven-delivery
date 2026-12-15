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

    def was_read(self, path: Path, data: bytes) -> None:
        """Hear that the graph read data from the file at path on disk (``read_here``); kept by none but one that joins
        what others write with it."""

    @contextmanager
    def read_here(self, is_heard: bool = False) -> Iterator[None]:
        """Have the reads this thread makes while the block runs get the texts of this graph's files alone: another
        session's graph of the same folder may wait with a text of its own for one. Each read from disk is told to this
        graph (``was_read``) when is_heard, as while its nodes are made from what is read."""
        token = _READING.set((self, is_heard))
        try:
            yield
        finally:
            _READING.reset(token)


_READING: ContextVar[tuple[TextsWaiting, bool] | None] = ContextVar("harness_graph_texts_waiting", default=None)
_EVERY_GRAPHS: WeakSet[TextsWaiting] = WeakSet()


def text_waiting(path: Path) -> str | None:
    """The whole text the file at path waits to be written with, for the graph reading on this thread, or for any when
    none does (*TextsWaiting*); none for a file that does not wait."""
    reading = _READING.get()
    for graph in [reading[0]] if reading is not None else list(_EVERY_GRAPHS):
        text = graph.text_of(path)
        if text is not None:
            return text
    return None


def tell_read(path: Path, data: bytes) -> None:
    """Tell the graph reading on this thread that it read data from the file at path, when it hears its reads
    (``TextsWaiting.read_here``)."""
    reading = _READING.get()
    if reading is not None and reading[1]:
        reading[0].was_read(path, data)


def mark_waiting(path: Path) -> int:
    """What a reader that keeps a file by its time and size keeps beside them, since neither changes as the file comes to
    wait, or waits with another text: 0 for a file that does not wait."""
    waiting = text_waiting(path)
    return 0 if waiting is None else hash(waiting) or 1


def read_as_text(waiting: str, encoding: str = "utf-8", errors: str = "strict") -> str:
    """waiting as ``Path.read_text`` reads a file that holds it: each line ending one new line, and bytes encoding does
    not take as errors says."""
    return io.StringIO(waiting.encode("utf-8", "surrogateescape").decode(encoding, errors), newline=None).read()
