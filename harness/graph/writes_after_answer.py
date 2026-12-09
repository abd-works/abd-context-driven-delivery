"""WritesAfterAnswer - the writes of a node edit in its other formats, made after the edit is answered."""

from __future__ import annotations

import threading
import weakref
from collections import deque
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog


class WritesAfterAnswer:
    """The writes of the edits a view made, in every format but the node's own, waiting to be made after the edit was
    answered: the view shows the edit once the change log and the graph hold it, and each format's badge stays yellow
    until its file holds it, since writing drawings and code took longer than the person should wait for the view.

    The writes are made in the order the edits were, each while the change log's turn is held, as every edit is made:
    a thread made for them takes the turn once the edit's call lets it go, and any other edit, or anything else that
    takes the turn and asks first (``write_waiting``), makes the writes still waiting itself, so a format never writes
    an edit after a later one, and the next edit finds every file as the last one left it. A write the process ends
    before is a change a format has not written, which the change log keeps and ``graph.synch`` writes."""

    def __init__(self, log: ChangeLog) -> None:
        self._log = log
        self._waiting: deque[Callable[[], None]] = deque()

    def add(self, write: Callable[[], None]) -> None:
        """Make write after the edit being answered, once the change log's turn is free."""
        self._waiting.append(write)
        threading.Thread(target=self.write_waiting, name="formats written after an edit's answer", daemon=True).start()

    def write_waiting(self) -> None:
        """Make every write still waiting, in the order they were added, while holding the change log's turn."""
        with self._log.taking_turns:
            while self._waiting:
                self._waiting.popleft()()


class WritesAfterAnswerOfLogs:
    """The *WritesAfterAnswer* of each change log the process holds, made the first time a log asks and let go of with
    it. The process keeps one (``WRITES_AFTER_ANSWER``)."""

    def __init__(self) -> None:
        self._writes: weakref.WeakKeyDictionary[ChangeLog, WritesAfterAnswer] = weakref.WeakKeyDictionary()
        self._guard = threading.Lock()

    def of(self, log: ChangeLog) -> WritesAfterAnswer:
        """The writes waiting on log."""
        with self._guard:
            writes = self._writes.get(log)
            if writes is None:
                writes = self._writes[log] = WritesAfterAnswer(log)
            return writes


WRITES_AFTER_ANSWER = WritesAfterAnswerOfLogs()
