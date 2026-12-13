"""SaveTurns - the turns a save of a graph takes between its nodes, its edges and the parts of its document."""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Callable, Iterable, Iterator, TypeVar

from harness.agent_tools.thread_waits import BACKGROUND_RUNS

Item = TypeVar("Item")

# How many nodes, edges or parts of the document a save takes between two looks at whether a call waits for the graph:
# a look takes a lock, and a few hundred items take a millisecond or two.
LOOK_EVERY = 256


class SaveGaveWay(Exception):
    """A save stopped part way, writing nothing, because a call waited for the graph it held (*SaveTurns*)."""

    def __init__(self) -> None:
        super().__init__("the save of the graph stopped to let a call waiting for the graph go first")


class SaveTurns:
    """The turns a save of a graph takes between its nodes, edges and document parts: the background's turns
    (``BACKGROUND_RUNS.through``), and, on a thread whose save gives way (``giving_way_while``), a look every
    ``LOOK_EVERY`` items at whether a call waits for the graph, which stops the save (*SaveGaveWay*), so the thread can
    let the graph go and save again once no call waits. A save holds the graph's reads from its first node to the file
    swapped in, 3 to 7 s on this repository's 247 MB graph, so a check arriving while a restart's catch-up saved waited
    it out, and took 17 s against its budget of 2 s (card c62eddea46ce). The process keeps one (``SAVE_TURNS``)."""

    def __init__(self) -> None:
        self._local = threading.local()

    @contextmanager
    def giving_way_while(self, waiting: Callable[[], bool]) -> Iterator[None]:
        """Stop a save this thread makes while inside as soon as waiting says a call waits for the graph."""
        before = getattr(self._local, "waiting", None)
        self._local.waiting = waiting
        try:
            yield
        finally:
            self._local.waiting = before

    def through(self, items: Iterable[Item]) -> Iterable[Item]:
        """items, through the background's turns, and on a thread whose save gives way, stopped with *SaveGaveWay* once
        a call waits for the graph."""
        turns = BACKGROUND_RUNS.through(items)
        waiting = getattr(self._local, "waiting", None)
        if waiting is None:
            return turns
        return self._stopped_when(turns, waiting)

    def _stopped_when(self, items: Iterable[Item], waiting: Callable[[], bool]) -> Iterator[Item]:
        for count, item in enumerate(items):
            if count % LOOK_EVERY == 0 and waiting():
                raise SaveGaveWay()
            yield item


SAVE_TURNS = SaveTurns()
