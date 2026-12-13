"""The files a chat's call put off reading, read after it answered in a worker (*PutOffReads*): after a restart they are
every file changed since the graph was saved, which on this repository took minutes in one refresh, while a validate
waited behind it (card 01e03b756548). They are read a batch at a time, giving way before each batch to the calls waiting
for the graph, and the graph is saved once the catch-up after a restart is read."""

import threading
from contextlib import nullcontext

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.put_off_reads import PUT_OFF_BATCH, PutOffReads


class _Reads:
    """A graph's reads that note, in order, each batch read with whether its rules ran, each time the reads gave way to
    the calls waiting for the graph, and each save of the caught-up graph."""

    def __init__(self) -> None:
        self.done: list[object] = []
        self._held = threading.Event()
        self._held.set()

    def hold_first_read(self) -> None:
        self._held.clear()

    def let_go(self) -> None:
        self._held.set()

    def in_background(self):
        return nullcontext()

    def give_way(self) -> None:
        self.done.append("gave way")

    def read_put_off(self, paths: list[str], checks: bool) -> None:
        self._held.wait(5)
        self.done.append((list(paths), checks))

    def save_caught_up(self) -> None:
        self.done.append("saved")


def _files(count: int, prefix: str = "file") -> list[str]:
    return [f"{prefix}-{index}.md" for index in range(count)]


def _read(reads: _Reads, *put_off: tuple[list[str], bool, bool]) -> list[object]:
    """What reads did once every file put off was read, each put off as (paths, checks, saves)."""
    later = PutOffReads(reads)
    for paths, checks, saves in put_off:
        later.add(paths, checks=checks, saves=saves)
    later.wait_until_read()
    return reads.done


with description("the files a chat's call put off reading"):

    with before.each:
        self.reads = _Reads()

    with context("that are more than one batch"):

        with before.each:
            self.files = _files(PUT_OFF_BATCH + 2)
            self.done = _read(self.reads, (self.files, False, False))

        with it("should read them a batch at a time, in the order they were put off"):
            expect([paths for paths, _checks in (step for step in self.done if isinstance(step, tuple))]).to(equal([self.files[:PUT_OFF_BATCH], self.files[PUT_OFF_BATCH:]]))

        with it("should give way to the calls waiting for the graph before each batch"):
            expect([step if isinstance(step, str) else "read" for step in self.done]).to(equal(["gave way", "read", "gave way", "read"]))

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
            expect([step if isinstance(step, str) else "read" for step in self.done]).to(equal(["gave way", "read", "gave way", "read", "saved"]))

    with context("with more put off while a batch is read"):

        with before.each:
            self.reads.hold_first_read()
            later = PutOffReads(self.reads)
            later.add(["first.md"], checks=False, saves=True)
            later.add(["second.md"], checks=False)
            self.reads.let_go()
            later.wait_until_read()

        with it("should save the graph only once everything put off is read"):
            expect(self.reads.done[-1]).to(equal("saved"))
