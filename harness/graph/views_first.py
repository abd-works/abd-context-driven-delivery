"""ViewsFirst: the practices a whole read gives the views first, while the rest of the graph is read after the call
answers (``GraphReads``)."""

from __future__ import annotations

import threading

from harness.agent_tools.thread_waits import THREAD_WAITS


class ViewsFirst:
    """The practices of a graph read whole for a chat's call with no saved graph to hold, read before the rest so the
    views of them show while the rest is read: those whose reading says it is read first (``PracticeReading.read_first``),
    Stories and UX, which the story editor, the board and the design canvas read. Read alone, with no rules, they took
    15.9 s on this repository, where the whole read took 152-194 s before any view showed, nearly all of it reading
    Clean Engineering and BDD (card 6f6d1e9fadaa).

    Between the two reads (``began`` to ``ended``) the read is under way: a view naming only the practices read first
    is answered from what the graph holds (``shows``), and every other call waits for the whole read (``wait``), since
    a graph holding part of the working copy would answer it rules found against nothing and links to nodes not read."""

    def __init__(self) -> None:
        # The keys of the practices the read under way reads first.
        self._first: frozenset[str] = frozenset()
        # Those keys once the graph holds those practices, until the rest is read; none otherwise.
        self._shown: frozenset[str] | None = None
        self._held = threading.Event()
        self._held.set()
        self._whole = threading.Event()
        self._whole.set()

    @property
    def under_way(self) -> bool:
        """Whether the practices read first are being read, or held while the rest is read."""
        return not self._whole.is_set()

    def began(self, keys: list[str]) -> None:
        """The practices keyed keys are being read first: the graph holds no part of the working copy whole until
        ``ended``."""
        self._first = frozenset(keys)
        self._held.clear()
        self._whole.clear()

    def shown(self) -> None:
        """The graph holds the practices read first, while the rest is read."""
        self._shown = self._first
        self._held.set()

    def ended(self) -> None:
        """The rest is read, or a read failed: every call reads the graph as it then holds it."""
        self._shown = None
        self._held.set()
        self._whole.set()

    def shows(self, practices: list[str]) -> bool:
        """Whether the graph holds every practice keyed practices, read first, while the rest is read."""
        shown = self._shown
        return shown is not None and set(practices) <= shown

    def wait(self, practices: list[str] | None = None) -> None:
        """Wait until the graph holds the practices keyed practices, when all were read first, else until the rest is
        read; at once when no read is under way. The wait holds no interpreter, so the slow-call watch counts it as
        waiting."""
        if not self.under_way:
            return
        read_first = practices is not None and set(practices) <= self._first
        with THREAD_WAITS.waiting():
            (self._held if read_first else self._whole).wait()
