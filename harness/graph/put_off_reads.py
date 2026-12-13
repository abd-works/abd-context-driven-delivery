"""PutOffReads - the files a chat's call asked a graph to read after it answered, read in a worker process."""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph_reads import GraphReads

# How many files one read of what was put off takes. A call that needs the graph's worker waits for the read under way,
# so a read of every file put off at once kept a validate waiting minutes behind a restart's catch-up: 83 files took 179
# s in one refresh (card 01e03b756548). One file a read costs about 1.5 s more each in the worker; five cost little more
# than one, and a call then waits for one short read, not the whole catch-up.
PUT_OFF_BATCH = 5


class PutOffReads:
    """The files a chat's call found the graph had not read and asked it to read after answering
    (``GraphReads.read_later``), such as the code a session's first file listing names, which DDD decides is a
    domain's only once the graph read it, or every file changed since the graph was saved, which a restart's catch-up
    puts off (``GraphReads.catch_up``). The call answers from what the graph holds at once; one thread of the graph's
    own reads them, ``PUT_OFF_BATCH`` files a refresh, each built in a worker process with the graph's reads let go of
    while the worker runs (``GraphReads.read_put_off``), until nothing is left. Before each batch, and while it waits for
    the worker, it gives way to every call waiting for the graph (``GraphReads.give_way``), so a call never waits out
    more than the batch under way. The thread answers no call, so a build it asked for would otherwise run in the cdd
    server's own interpreter, which answers every chat. A batch runs the rules on its files when any file in it was put
    off asking for them; files put off for a view, such as those a restarted server finds changed, ask for none, since a
    view shows no violations and the rules take minutes on a large graph. Files put off asking for the graph to be saved
    once read, as a catch-up does, have it saved once nothing put off is left to read (``GraphReads.save_caught_up``),
    so the next restart catches up only what changed since."""

    def __init__(self, reads: GraphReads) -> None:
        self._reads = reads
        self._guard = threading.Lock()
        # Each file put off and not taken for a read yet, in the order it was put off, with whether it asked for the
        # rules to run on it.
        self._waiting: dict[str, bool] = {}
        # The files the read under way is reading, and whether it runs the rules on them.
        self._taken: list[str] = []
        self._checks_taken = False
        # Whether a file put off asked for the graph to be saved once everything put off is read.
        self._saves = False
        self._read = threading.Event()
        self._read.set()

    @property
    def waiting(self) -> list[str]:
        """The files put off and not read yet, those being read now included."""
        with self._guard:
            return list(dict.fromkeys([*self._taken, *self._waiting]))

    def add(self, paths: list[str], checks: bool = True, saves: bool = False) -> None:
        """Read paths into the graph after this call answers, a batch at a time, running the rules on them unless
        checks is off, and save the graph once everything put off is read when saves asks."""
        with self._guard:
            for path in paths:
                self._waiting[path] = self._waiting.get(path, False) or checks
            self._saves = self._saves or saves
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
            self._saves = False
            if not self._taken:
                self._read.set()
        self._read.wait()

    def _start(self) -> None:
        threading.Thread(target=self._run, name="put-off-reads", daemon=True).start()

    def _run(self) -> None:
        """Refresh what is put off, a batch at a time, giving way to the calls waiting for the graph before each, until
        nothing is; then save the graph when a file put off asked for it. A refresh that fails leaves the graph stale, so
        the next read of it reads it whole again and says why; the failure is raised on this thread, and the files put
        off since wait for the next call that puts one off."""
        try:
            with self._reads.in_background():
                while self._take():
                    self._reads.give_way()
                    self._reads.read_put_off(self._taken, checks=self._checks_taken)
        except BaseException:
            with self._guard:
                self._taken = []
                self._read.set()
            raise

    def _take(self) -> bool:
        """Take the next batch of files put off; with none left, save the graph when a file put off asked for it, then
        say every read is done, in the same step as finding none left, so a file put off from now on starts a thread of
        its own. Files put off while the graph is saved are taken next."""
        while True:
            with self._guard:
                batch = list(self._waiting)[:PUT_OFF_BATCH]
                self._taken = batch
                self._checks_taken = any([self._waiting.pop(path) for path in batch])
                if batch:
                    return True
                saves, self._saves = self._saves, False
                if not saves:
                    self._read.set()
                    return False
            self._reads.save_caught_up()
