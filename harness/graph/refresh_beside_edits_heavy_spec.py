"""Files read again, and the whole project checked, on threads of their own while a tool renames a class and somebody saves
one of its files by hand: every screen shows the edit from its answer on, and the graph ends as the files are (card
8821c7a75dd6)."""

import random
import threading
import time
from collections.abc import Callable

import cdd_guidance.actions  # noqa: F401 - a check asks the registered actions
from expects import be_above, be_empty, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph.waiting_shop_spec_support import FILES, Shop
from harness.process.file_swap import FileSwap

_SECONDS = 8
# How long apart somebody saves the file by hand, as an editor that saves while a person types.
_SAVED_EVERY_SECONDS = 0.15
_BY_HAND = "use/first.py"


class _Beside:
    """What other threads do again and again until stopped, with each call that failed."""

    def __init__(self) -> None:
        self.failed: list[str] = []
        self._stopped = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self, call: Callable[[], object], every: float = 0) -> None:
        self._threads.append(threading.Thread(target=self._again, args=(call, every)))
        self._threads[-1].start()

    def stop(self) -> None:
        self._stopped.set()
        for thread in self._threads:
            thread.join()

    def _again(self, call: Callable[[], object], every: float) -> None:
        while not self._stopped.is_set():
            try:
                call()
            except Exception as failed:  # noqa: BLE001 - the spec asks what failed
                self.failed.append(repr(failed))
            self._stopped.wait(every)


def _saved_by_hand(shop: Shop) -> None:
    """Save the file as an editor does that has just read it: its words, with one more line at the end."""
    path = shop.project.root / _BY_HAND
    read = FileSwap(path).read_bytes()
    FileSwap(path).write_bytes(read + b"# seen\n")


with description("edits made while other calls read the files again, check them, and somebody saves one by hand") as self:
    with before.all:
        shop, beside = Shop(), _Beside()
        shop.callers
        reads, files = shop.project.graph.reads, [str(shop.project.root / file) for file in FILES]
        beside.start(lambda: shop.project.graph.refresh(random.sample(files, random.randint(1, len(files)))))
        beside.start(lambda: reads.refreshed(random.sample(files, 2), shop.project.root / ".sessions" / f"checked-{time.monotonic_ns()}.json", joins=True))
        beside.start(lambda: reads.refreshed(["."], shop.project.root / ".sessions" / f"whole-{time.monotonic_ns()}.json"), every=0.2)
        beside.start(lambda: _saved_by_hand(shop), every=_SAVED_EVERY_SECONDS)
        self.shown, self.edits, names, ends = [], 0, ["Job", "Task"], time.monotonic() + _SECONDS
        while time.monotonic() < ends:
            now, new = names
            shop.renamed(new, f"work/{now.lower()}")
            with reads.taken():
                line = shop.lines_shown
            if line != f"def second(job: {new}) -> None:":
                self.shown.append((new, line))
            names.reverse()
            self.edits += 1
        beside.stop()
        shop.called("graph.synch")
        shop.read_changed(*FILES)
        self.failed, self.differences = beside.failed, shop.project.differences

    with after.all:
        projects_closed()

    with it("should have each edit shown from its answer on"):
        expect(self.edits).to(be_above(5))
        expect(self.shown).to(be_empty)

    with it("should have no call fail"):
        expect(self.failed).to(be_empty)

    with it("should leave the graph as the files are"):
        expect(self.differences).to(equal(set()))
