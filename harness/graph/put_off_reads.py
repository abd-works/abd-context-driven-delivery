"""PutOffReads - the files a chat's call asked a graph to read after it answered, read in a worker process."""

from __future__ import annotations

import threading
import time
import weakref
from typing import TYPE_CHECKING

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.agent_tools.worker_process import WorkerStopped

if TYPE_CHECKING:
    from harness.graph.graph_reads import GraphReads

# How many files one read of what was put off takes. A call that needs the graph's worker waits for the read under way,
# so a read of every file put off at once kept a validate waiting minutes behind a restart's catch-up: 83 files took 179
# s in one refresh (card 01e03b756548). Reading several files a refresh saves nothing: on this repository's catch-up of
# 313 files, ten read one at a time took 2.2 s each on average, and four reads of five took 16 s each, 3.2 s a file,
# one of them 37 s for one slow file. One file a read, a call waits out one file at most (card 4f01d4c31b2c).
PUT_OFF_BATCH = 1
# How long a catch-up after a restart reads before it saves the graph again: about 300 files take ten minutes and more,
# and a restart before the save at its end threw all of it away, while a save takes about 4 s (card 4f01d4c31b2c).
CATCH_UP_SAVE_SECONDS = 180.0
# How long a catch-up runs the rules its reads have not yet run before it saves the graph again: a restart before the save threw away
# every batch run since, and the next restart run them again (card c62eddea46ce), while a save takes about 4 s.
RULES_RUN_SAVE_SECONDS = 30.0


class PutOffReadings:
    """Every graph's put-off reads in this process, so a server told it is about to be stopped halts them all
    (``halt_every``) before it stops their workers and saves each graph: a read started after that would run in a new
    worker nobody stops, and keep a graph changing while it is saved. The process keeps one (``PUT_OFF_READINGS``)."""

    def __init__(self) -> None:
        self._readings: weakref.WeakSet[PutOffReads] = weakref.WeakSet()
        self._guard = threading.Lock()

    def keep(self, reads: PutOffReads) -> None:
        with self._guard:
            self._readings.add(reads)

    def halt_every(self) -> None:
        """Halt every graph's put-off reads (``PutOffReads.halt``)."""
        for reads in self._kept():
            reads.halt()

    def resume_every(self) -> None:
        """Let every graph's halted put-off reads go on (``PutOffReads.resume``), as a server whose stop was called off
        asks."""
        for reads in self._kept():
            reads.resume()

    def _kept(self) -> list[PutOffReads]:
        with self._guard:
            return list(self._readings)


PUT_OFF_READINGS = PutOffReadings()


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
    so the next restart catches up only what changed since, then the rules their reads have not yet run run in the graph's worker a
    batch at a time (``GraphReads.run_rules_batch_not_yet_run``), the graph saved now and then while they are run and once they are,
    and every ``save_every_seconds`` while files are left, so a
    restart before the end keeps what was read. A server about to be stopped halts the reads (``halt``); a read its stop
    cut off, its worker stopped, is put back with the files not read and halts them too; a stop called off lets them go
    on (``resume``)."""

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
        # Whether the reads, once nothing put off is left, run the rules they have not yet run, a batch at a time.
        self._runs_rules_not_yet_run = False
        # How long the reads run before they save the graph again, while files asking for it are left; a spec gives none.
        self.save_every_seconds = CATCH_UP_SAVE_SECONDS
        # How long the running of the rules not yet run runs before it saves the graph again; a spec gives none.
        self.save_rules_run_every_seconds = RULES_RUN_SAVE_SECONDS
        self._saved_at = time.monotonic()
        # Whether the server's stop halted the reads, which then take no file again in this process.
        self._halted = False
        self._read = threading.Event()
        self._read.set()
        PUT_OFF_READINGS.keep(self)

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
            if self._halted or not self._read.is_set():
                return
            self._read.clear()
            self._saved_at = time.monotonic()
        self._start()

    def halt(self) -> None:
        """Take no file again, as a server about to be stopped asks: the read under way ends as it ends, or as its
        stopped worker ends it, and the files not read stay put off, for no read of this process."""
        with self._guard:
            self._halted = True

    def resume(self) -> None:
        """Take files again, as a server whose stop was called off asks: the files left put off are read, the one a
        stopped worker cut off first, and the graph saved once they are read when a file put off asked for it, and the
        running of the rules not yet run the stop cut off goes on."""
        with self._guard:
            if not self._halted:
                return
            self._halted = False
            if not (self._waiting or self._runs_rules_not_yet_run) or not self._read.is_set():
                return
            self._read.clear()
            self._saved_at = time.monotonic()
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
            self._runs_rules_not_yet_run = False
            if not self._taken:
                self._read.set()
        self._read.wait()

    def _start(self) -> None:
        threading.Thread(target=self._run, name="put-off-reads", daemon=True).start()

    def _run(self) -> None:
        """Refresh what is put off, a batch at a time, giving way to the calls waiting for the graph before each, and
        saving the graph now and then while a catch-up runs, until nothing is left or the reads are halted; then save the
        graph when a file put off asked for it. A refresh that fails leaves the graph stale, so the next read of it reads
        it whole again and says why; the failure is raised on this thread, and the files put off since wait for the next
        call that puts one off. A refresh the server's stop cut off is put back, and the reads halt. It is a run in the
        background (``BACKGROUND_RUNS``), so a save gives way to the calls beside it and the slow-call watch names it, and
        each batch, save and running of the rules not yet run takes the background's turn (``BACKGROUND_RUNS.one_at_a_time``):
        right after a restart every open session catches up, and three sessions' catch-ups taking their workers' answers
        and saving their graphs at once in the server's interpreter held board.overview 3 s, and over 10 s on main (#217)."""
        try:
            with BACKGROUND_RUNS.running("put-off-reads, reading the files a call put off into the graph"), self._reads.in_background():
                while self._take():
                    self._reads.give_way()
                    with BACKGROUND_RUNS.one_at_a_time():
                        self._reads.read_put_off(self._taken, checks=self._checks_taken)
                    self._saved_now_and_then()
        except WorkerStopped:
            self._put_back()
        except BaseException:
            with self._guard:
                self._taken = []
                self._read.set()
            raise

    def _take(self) -> bool:
        """Take the next batch of files put off; with none left, or the reads halted, save the graph when a file put off
        asked for it and the reads were not halted, and run the rules its reads with none have not yet run (``_caught_up``), then say
        every read is done, in the same step as finding none left, so a file put off from now on starts a thread of its
        own. Files put off while the graph is saved or the rules are run are taken next, and the running goes on after
        them."""
        while True:
            with self._guard:
                if self._halted:
                    self._taken = []
                    self._read.set()
                    return False
                batch = list(self._waiting)[:PUT_OFF_BATCH]
                self._taken = batch
                self._checks_taken = any([self._waiting.pop(path) for path in batch])
                if batch:
                    return True
                saves, self._saves = self._saves, False
                self._runs_rules_not_yet_run = self._runs_rules_not_yet_run or saves
                if not self._runs_rules_not_yet_run:
                    self._read.set()
                    return False
            self._caught_up(saves)

    def _caught_up(self, saves: bool) -> None:
        """Save the graph a catch-up read, when saves asks, then run, in the graph's worker, the rules its reads ran none
        of have not yet run, a batch at a time (``_run``): otherwise the first edit after a restart run them all, every node of
        26 000 the catch-up's reads reached, while the person waited (card b0242b16771f). The save comes first, so a
        restart while the rules run keeps what was read."""
        if saves:
            self._saved()
        self._run_rules_not_yet_run()

    def _run_rules_not_yet_run(self) -> None:
        """Run the rules not yet run a batch at a time (``GraphReads.run_rules_batch_not_yet_run``), giving way before each to the calls
        waiting for the graph, so a check arriving meanwhile waits out one batch, not the minute the whole running takes
        on this repository (card c62eddea46ce); saving the graph every ``save_rules_run_every_seconds`` and once a running ends,
        so a restart part way starts from what was run. It stops, to go on later, when files are put off meanwhile, which
        are read first, or the reads are halted."""
        unsaved = False
        while True:
            with self._guard:
                if self._halted or self._waiting:
                    return
            self._reads.give_way()
            with BACKGROUND_RUNS.one_at_a_time():
                run = self._reads.run_rules_batch_not_yet_run()
            if not run:
                break
            unsaved = not self._saved_while_running_rules()
        with self._guard:
            self._runs_rules_not_yet_run = False
        if unsaved:
            self._saved()

    def _saved_while_running_rules(self) -> bool:
        """Save the graph when the running has run ``save_rules_run_every_seconds`` since the graph was last saved; whether
        it saved."""
        with self._guard:
            due = time.monotonic() - self._saved_at >= self.save_rules_run_every_seconds
        if due:
            self._saved()
        return due

    def _saved(self) -> None:
        """Save the graph as far as the catch-up has read and run, taking the background's turn."""
        with BACKGROUND_RUNS.one_at_a_time():
            self._reads.save_caught_up()
        with self._guard:
            self._saved_at = time.monotonic()

    def _saved_now_and_then(self) -> None:
        """Save the graph when a file put off asked for it, files are left to read, and the reads have run
        ``save_every_seconds`` since they last saved it."""
        with self._guard:
            due = self._saves and bool(self._waiting) and not self._halted and time.monotonic() - self._saved_at >= self.save_every_seconds
        if due:
            self._saved()

    def _put_back(self) -> None:
        """Put the files the read the server's stop cut off back first among those put off, halt the reads, and say
        every read is done."""
        with self._guard:
            self._waiting = {**{path: self._checks_taken for path in self._taken}, **self._waiting}
            self._taken = []
            self._halted = True
            self._read.set()
