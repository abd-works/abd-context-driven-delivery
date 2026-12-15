"""The files a chat's call put off reading, read after it answered in a worker (*PutOffReads*): after a restart they are
every file changed since the graph was saved, which on this repository took minutes in one refresh, while a validate
waited behind it (card 01e03b756548). They are read one file at a time, giving way before each to the calls waiting for
the graph, so a call waits out one file at most, not a batch holding a slow one (card 4f01d4c31b2c). The graph is saved
once the catch-up after a restart is read, and every few minutes while it runs, so a restart keeps what it read; a
server's stop halts it, a read its stop cut off is put back, and a stop called off lets it go on."""

import errno
import threading
import time
from contextlib import nullcontext

from expects import equal, expect
from mamba import before, context, description, it

from harness.agent_tools.worker_process import WorkerStopped
from harness.graph.graph_build import WorkerAnswerNotWritten
from harness.graph.put_off_reads import PUT_OFF_BATCH, PutOffReads


class _Reads:
    """A graph's reads that note, in order, each batch read with whether its rules ran, each time the reads gave way to
    the calls waiting for the graph, and each save of the caught-up graph."""

    def __init__(self) -> None:
        self.done: list[object] = []
        self._held = threading.Event()
        self._held.set()
        # Set once the first read takes its files, so a spec halts the reads while it is read, not before.
        self.began = threading.Event()
        # Whether the next read is cut off by a server's stop, as its worker was stopped.
        self.stopped = False
        # Whether running the rules not yet run is cut off by a server's stop, as its worker was stopped.
        self.stops_running = False
        # How many batches of the rules not yet run are left to pay, and what happens as the first is run.
        self.not_run_batches = 1
        self.on_first_run = lambda: None
        # How many saves, and how many reads, the disk refuses for lack of space before it takes one, and what happens
        # as it refuses one.
        self.saves_refused = 0
        self.reads_refused = 0
        self.on_refused = lambda: None
        # The failure a refused read raises: the disk's own error, as for a worker's order, or a worker's answer not
        # written.
        self.read_refusal: type[OSError] = OSError
        # What the chat was told of each refusal: the file the disk refused.
        self.told: list[str] = []

    def hold_first_read(self) -> None:
        self._held.clear()

    def let_go(self) -> None:
        self._held.set()

    def in_background(self):
        return nullcontext()

    def give_way(self) -> None:
        self.done.append("gave way")

    def read_put_off(self, paths: list[str], checks: bool) -> None:
        self.began.set()
        self._held.wait(5)
        if self.stopped:
            raise WorkerStopped("harness.graph.graph_worker")
        if self.reads_refused:
            self.reads_refused -= 1
            self._refused("read refused", "order.json", self.read_refusal)
        self.done.append((list(paths), checks))

    def save_caught_up(self) -> None:
        if self.saves_refused:
            self.saves_refused -= 1
            self._refused("save refused", "graph.json", OSError)
        self.done.append("saved")

    def _refused(self, step: str, file: str, refusal: type[OSError]) -> None:
        """Refuse the write of file as a full disk does, with refusal."""
        self.done.append(step)
        self.on_refused()
        raise refusal(errno.ENOSPC, "No space left on device", file)

    def tell_no_space(self, refused: OSError, retry_seconds: float) -> None:
        self.told.append(refused.filename)

    def run_rules_batch_not_yet_run(self) -> bool:
        if self.stops_running:
            raise WorkerStopped("harness.graph.graph_worker")
        if not self.not_run_batches:
            return False
        self.not_run_batches -= 1
        self.done.append("ran rules")
        if self.done.count("ran rules") == 1:
            self.on_first_run()
        return True


def _files(count: int, prefix: str = "file") -> list[str]:
    return [f"{prefix}-{index}.md" for index in range(count)]


def _steps(done: list[object]) -> list[str]:
    return [step if isinstance(step, str) else "read" for step in done]


def _read(reads: _Reads, *put_off: tuple[list[str], bool, bool], save_every_seconds: float | None = None) -> list[object]:
    """What reads did once every file put off was read, each put off as (paths, checks, saves)."""
    later = PutOffReads(reads)
    if save_every_seconds is not None:
        later.save_every_seconds = save_every_seconds
    for paths, checks, saves in put_off:
        later.add(paths, checks=checks, saves=saves)
    later.wait_until_read()
    return reads.done


with description("the files a chat's call put off reading"):

    with before.each:
        self.reads = _Reads()

    with context("that are several"):

        with before.each:
            self.files = _files(3)
            self.done = _read(self.reads, (self.files, False, False))

        with it("should read them one file at a time, in the order they were put off"):
            expect([paths for paths, _checks in (step for step in self.done if isinstance(step, tuple))]).to(equal([[path] for path in self.files]))

        with it("should give way to the calls waiting for the graph before each file"):
            expect(_steps(self.done)).to(equal(["gave way", "read"] * 3))

        with it("should save nothing when no read asked for it"):
            expect("saved" in self.done).to(equal(False))

    with context("some put off asking for the rules and some not"):

        with before.each:
            self.asking = _files(PUT_OFF_BATCH, "asking")
            self.done = _read(self.reads, (_files(PUT_OFF_BATCH), False, False), (self.asking, True, False))

        with it("should run the rules only on the batch of the files that asked for them"):
            expect([checks for _paths, checks in (step for step in self.done if isinstance(step, tuple))]).to(equal([False, True]))

    with context("that a catch-up after a restart put off, asking the graph to be saved once they are read"):

        with before.each:
            self.done = _read(self.reads, (_files(PUT_OFF_BATCH + 1), False, True))

        with it("should save the graph once, after the last batch"):
            expect(_steps(self.done)[:5]).to(equal(["gave way", "read", "gave way", "read", "saved"]))

        # Card b0242b16771f: a catch-up reads with no rules, so the first edit after a restart run every rule it not yet run.
        with it("should then run the rules it not yet run, giving way first, and save the graph run"):
            expect(_steps(self.done)[5:]).to(equal(["gave way", "ran rules", "gave way", "saved"]))

        with context("that runs longer than the time between saves"):

            with it("should save the graph after each batch that leaves files to read, and once at the end"):
                done = _read(_Reads(), (_files(3), False, True), save_every_seconds=0)
                expect(_steps(done)).to(equal(["gave way", "read", "saved", "gave way", "read", "saved", "gave way", "read", "saved", "gave way", "ran rules", "gave way", "saved"]))

    with context("that a server's stop halts while a file is read"):

        with before.each:
            self.files = _files(3)
            self.reads.hold_first_read()
            self.later = PutOffReads(self.reads)
            self.later.add(self.files, checks=False, saves=True)
            self.reads.began.wait(5)
            self.later.halt()
            self.reads.let_go()
            self.later.wait_until_read()

        with it("should read no file after the one under way"):
            expect(_steps(self.reads.done)).to(equal(["gave way", "read"]))

        with it("should still name the files it did not read as put off"):
            expect(self.later.waiting).to(equal(self.files[1:]))

        # Card 5c2ff9398558: a stop that never came after the server was asked to stop left the catch-up halted for as
        # long as that server ran.
        with context("whose stop is called off"):

            with before.each:
                self.later.resume()
                self.later.wait_until_read()

            with it("should read the files it did not read, and save the graph once they are read"):
                expect(_steps(self.reads.done)).to(equal(["gave way", "read", "gave way", "read", "gave way", "read", "saved", "gave way", "ran rules", "gave way", "saved"]))

    with context("whose read the server's stop cut off, its worker stopped"):

        with before.each:
            self.files = _files(3)
            self.reads.stopped = True
            self.later = PutOffReads(self.reads)
            self.later.add(self.files, checks=False, saves=True)
            self.later.wait_until_read()

        with it("should read nothing more and save nothing"):
            expect(_steps(self.reads.done)).to(equal(["gave way"]))

        with it("should put the file it was reading back with the others"):
            expect(self.later.waiting).to(equal(self.files))

        with context("whose stop is called off"):

            with before.each:
                self.reads.stopped = False
                self.later.resume()
                self.later.wait_until_read()

            with it("should read every file again, the one it was reading first"):
                expect([paths for paths, _checks in (step for step in self.reads.done if isinstance(step, tuple))]).to(equal([[path] for path in self.files]))

    with context("whose running of the rules not yet run the server's stop cut off, its worker stopped"):

        with before.each:
            self.reads.stops_running = True
            self.later = PutOffReads(self.reads)
            self.later.add(_files(1), checks=False, saves=True)
            self.later.wait_until_read()

        with it("should end, having read and saved the graph before"):
            expect(_steps(self.reads.done)).to(equal(["gave way", "read", "saved", "gave way"]))

        with it("should leave no file put off"):
            expect(self.later.waiting).to(equal([]))

    with context("with more put off while a batch is read"):

        with before.each:
            self.reads.hold_first_read()
            later = PutOffReads(self.reads)
            later.add(["first.md"], checks=False, saves=True)
            later.add(["second.md"], checks=False)
            self.reads.let_go()
            later.wait_until_read()

        with it("should save the graph only once everything put off is read"):
            expect(_steps(self.reads.done)[-6:]).to(equal(["read", "saved", "gave way", "ran rules", "gave way", "saved"]))

    with context("that a check read itself meanwhile"):

        with before.each:
            self.reads.hold_first_read()
            self.later = PutOffReads(self.reads)
            self.later.add(["first.md"], checks=False)
            self.reads.began.wait(5)
            self.later.add(["second.md", "third.md"], checks=False)
            self.later.drop(["second.md"])
            self.left = self.later.waiting
            self.reads.let_go()
            self.later.wait_until_read()

        with it("should leave that one out"):
            expect(self.left).to(equal(["first.md", "third.md"]))

    # Card 239bd14224e3: the save of the main session's caught-up graph failed with 'OSError: [Errno 28] No space left on
    # device', which ended the put-off-reads thread, so nothing put off was read again until a restart.
    with context("that a catch-up put off, whose save the disk refuses for lack of space"):

        with before.each:
            self.reads.saves_refused = 2
            self.later = _refused_until_space(self.reads)

        with it("should tell the chat once, naming the file it could not write"):
            expect(self.reads.told).to(equal(["graph.json"]))

        with it("should go on, saving the graph again after a wait until the disk takes it, then run the rules not yet run"):
            expect(_steps(self.reads.done)).to(equal(["gave way", "read", "save refused", "save refused", "saved", "gave way", "ran rules", "gave way", "saved"]))

    with context("whose read the disk refuses for lack of space, as the worker's order is not written"):

        with before.each:
            self.files = _files(2)
            self.reads.reads_refused = 1
            self.later = _refused_until_space(self.reads, self.files)

        with it("should tell the chat, naming the file it could not write"):
            expect(self.reads.told).to(equal(["order.json"]))

        with it("should read the file again after a wait, before the files after it"):
            expect([paths for paths, _checks in (step for step in self.reads.done if isinstance(step, tuple))]).to(equal([[path] for path in self.files]))

    # Card 7e9689727958: a worker that ran out of space writing its answer ended the reads' thread.
    with context("whose read the worker could not answer for lack of space"):

        with before.each:
            self.files = _files(2)
            self.reads.reads_refused = 1
            self.reads.read_refusal = WorkerAnswerNotWritten
            self.later = _refused_until_space(self.reads, self.files)

        with it("should tell the chat once"):
            expect(len(self.reads.told)).to(equal(1))

        with it("should read the file again after a wait, before the files after it"):
            expect([paths for paths, _checks in (step for step in self.reads.done if isinstance(step, tuple))]).to(equal([[path] for path in self.files]))

    with context("that a server's stop halts while it waits for space"):

        with before.each:
            refused = threading.Event()
            self.reads.saves_refused = 1
            self.reads.on_refused = refused.set
            self.later = PutOffReads(self.reads)
            self.later.add(_files(1), checks=False, saves=True)
            refused.wait(5)
            self.later.halt()
            self.later.wait_until_read()

        with it("should stop waiting and save nothing more"):
            expect(_steps(self.reads.done)).to(equal(["gave way", "read", "save refused"]))

        with context("whose stop is called off"):

            with it("should save the graph it could not save, then run the rules not yet run"):
                self.later.resume()
                self.later.wait_until_read()
                expect(_steps(self.reads.done)[3:]).to(equal(["saved", "gave way", "ran rules", "gave way", "saved"]))


def _refused_until_space(reads: _Reads, files: list[str] | None = None) -> PutOffReads:
    """A catch-up of files, one by default, asking the graph saved, that tries again at once after the disk refuses."""
    later = PutOffReads(reads)
    later.retry_seconds = 0
    later.add(files or _files(1), checks=False, saves=True)
    later.wait_until_read()
    return later


def _run_batches(reads: _Reads, not_run_batches: int, save_rules_run_every_seconds: float | None = None, on_first_run=None) -> PutOffReads:
    """A catch-up of one file, asking the graph saved, whose reads have not yet run not_run_batches batches of rules."""
    reads.not_run_batches = not_run_batches
    later = PutOffReads(reads)
    if save_rules_run_every_seconds is not None:
        later.save_rules_run_every_seconds = save_rules_run_every_seconds
    if on_first_run is not None:
        reads.on_first_run = lambda: on_first_run(later)
    later.add(_files(1), checks=False, saves=True)
    later.wait_until_read()
    return later


# Card c62eddea46ce: a catch-up run every rule not yet run in one refresh, holding the graph's worker a minute, and a check that
# arrived meanwhile waited it out; a restart before the running ended run it all again.
with description("the rules a catch-up after a restart has not yet run, run once its files are read"):

    with before.each:
        self.reads = _Reads()

    with context("in several batches"):

        with it("should run them a batch at a time, giving way before each, and save the graph once they are run"):
            _run_batches(self.reads, 3)
            expect(_steps(self.reads.done)[3:]).to(equal(["gave way", "ran rules", "gave way", "ran rules", "gave way", "ran rules", "gave way", "saved"]))

        with context("run longer than the time between saves"):

            with it("should save the graph after each batch, so a restart keeps what was run"):
                _run_batches(self.reads, 2, save_rules_run_every_seconds=0)
                expect(_steps(self.reads.done)[3:]).to(equal(["gave way", "ran rules", "saved", "gave way", "ran rules", "saved", "gave way"]))

    with context("with a file put off while a batch is run"):

        with it("should read the file before the next batch, then go on running"):
            _run_batches(self.reads, 2, on_first_run=lambda later: later.add(["meanwhile.md"], checks=False))
            expect(_steps(self.reads.done)[3:]).to(equal(["gave way", "ran rules", "gave way", "read", "gave way", "ran rules", "gave way", "saved"]))

    with context("that a server's stop halts while a batch is run"):

        with before.each:
            self.later = _run_batches(self.reads, 2, on_first_run=lambda later: later.halt())

        with it("should pay no batch after the one under way"):
            expect(_steps(self.reads.done)[3:]).to(equal(["gave way", "ran rules"]))

        with context("whose stop is called off"):

            with it("should run the batches left, and save the graph once they are run"):
                self.later.resume()
                self.later.wait_until_read()
                expect(_steps(self.reads.done)[3:]).to(equal(["gave way", "ran rules", "gave way", "ran rules", "gave way", "saved"]))


def _let_others_run() -> None:
    """Give the interpreter to the other threads for about half a millisecond, as a batch waiting on its worker does: a
    sleep on Windows waits out its clock tick, about 15 ms."""
    began = time.perf_counter()
    while time.perf_counter() - began < 0.0005:
        time.sleep(0)


class _ReadsSide(_Reads):
    """A graph's reads beside another graph's, noting how many batches of all of them are read at once."""

    def __init__(self, reading: list[int], most: list[int]) -> None:
        super().__init__()
        self._reading = reading
        self._most = most

    def read_put_off(self, paths: list[str], checks: bool) -> None:
        self._reading[0] += 1
        self._most[0] = max(self._most[0], self._reading[0])
        _let_others_run()
        self._reading[0] -= 1
        super().read_put_off(paths, checks)


# #219: three sessions' put-off reads ran at once after a restart; each batch takes the background's turn.
with description("the files put off by the calls of two sessions, each in its own graph"):

    with it("should read one batch at a time, never two graphs' batches at once"):
        reading, most = [0], [0]
        first, second = PutOffReads(_ReadsSide(reading, most)), PutOffReads(_ReadsSide(reading, most))
        first.add(_files(4, "first"), checks=False)
        second.add(_files(4, "second"), checks=False)
        first.wait_until_read()
        second.wait_until_read()
        expect(most[0]).to(equal(1))
