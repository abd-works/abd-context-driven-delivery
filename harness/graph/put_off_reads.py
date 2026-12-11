"""PutOffReads - the files a chat's call asked a graph to read after it answered, read in a worker process."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph_reads import GraphReads


class PutOffReads:
    """The files a chat's call found the graph had not read and asked it to read after answering
    (``GraphReads.read_later``), such as the code a session's first file listing names, which DDD decides is a
    domain's only once the graph read it. The call answers from what the graph holds at once; one thread of the graph's
    own refreshes every file put off by then in one refresh, built in a worker process with the graph's reads let go
    of while the worker runs (``GraphReads.read_put_off``), so the next chat's call never waits out its build, until
    nothing is left. The thread answers no call, so a build it asked for would otherwise run in the cdd
    server's own interpreter, which answers every chat. A read runs the rules on its files when any file it takes was put
    off asking for them; files put off for a view, such as those a restarted server finds changed in a practice it
    checks, ask for none, since a view shows no violations and the rules take minutes on a large graph."""

    def __init__(self, reads: GraphReads) -> None:
        self._reads = reads
        self._guard = threading.Lock()
        # Each file put off and not taken for a read yet, in the order it was put off.
        self._waiting: dict[str, None] = {}
        # The files the read under way is reading.
        self._taken: list[str] = []
        # Whether a file waiting, or taken for the read under way, was put off asking for the rules to run on it.
        self._checks_waiting = False
        self._checks_taken = False
        self._read = threading.Event()
        self._read.set()

    @property
    def waiting(self) -> list[str]:
        """The files put off and not read yet, those being read now included."""
        with self._guard:
            return list(dict.fromkeys([*self._taken, *self._waiting]))

    def add(self, paths: list[str], checks: bool = True) -> None:
        """Read paths into the graph after this call answers, with whatever else is put off by the time the read
        starts, running the rules on them unless checks is off."""
        with self._guard:
            self._waiting.update(dict.fromkeys(paths))
            self._checks_waiting = self._checks_waiting or checks
            if not self._read.is_set():
                return
            self._read.clear()
        self._start()

    def wait_until_read(self) -> None:
        """Wait until every file put off so far has been read into the graph, or its read failed."""
        self._read.wait()

    def stop(self) -> None:
        """Read nothing more that was put off: the files no read has taken yet are dropped, and the read under way, if
        any, is waited for, so a graph let go of, such as a session's whose project is being removed, reads no folder
        that is going."""
        with self._guard:
            self._waiting = {}
            if not self._taken:
                self._read.set()
        self._read.wait()

    def _start(self) -> None:
        threading.Thread(target=self._run, name="put-off-reads", daemon=True).start()

    def _run(self) -> None:
        """Refresh what is put off, one refresh for all of it, until nothing is. A refresh that fails leaves the graph
        stale, so the next read of it reads it whole again and says why; the failure is raised on this thread, and the
        files put off since wait for the next call that puts one off."""
        try:
            while self._take():
                self._reads.read_put_off(self._taken, checks=self._checks_taken)
        except BaseException:
            with self._guard:
                self._taken = []
                self._read.set()
            raise

    def _take(self) -> bool:
        """Take every file put off for the next refresh; with none left, say every read is done, in the same step, so a
        file put off from now on starts a thread of its own."""
        with self._guard:
            self._taken, self._waiting = list(self._waiting), {}
            self._checks_taken, self._checks_waiting = self._checks_waiting, False
            if not self._taken:
                self._read.set()
                return False
            return True
