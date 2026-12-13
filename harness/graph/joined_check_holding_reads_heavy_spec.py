"""Two after-edit checks that each hold the graph's reads for their whole check, as a session's check of a changed
artifact does (``ChangedArtifact.check``), arrive while another refresh has the graph's worker and join one refresh,
built in a real worker process. The one that carries it out lets the reads go while its worker runs and takes them back
once the worker answers; the other waits for that answer. It waited holding the reads it took for its check, so the
first never took them back, and every call on the graph waited for ever behind the two (card 9dff947f583e: after a
restart the live server's validate, put-off reads, put-off checks and a render's refresh all waited on the reads)."""

import shutil
import threading
import time
from pathlib import Path

from expects import be_true, equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FIRST = "shop/cart.py"
_CHECKED = ["shop/till.py", "shop/basket.py"]
_WAIT_SECONDS = 120
# How long the checks are given to end once the refresh ahead of them has answered: a refresh of one small file in a
# kept worker takes a few seconds.
_END_SECONDS = 60
_LOOK_SECONDS = 0.01


def _class(name: str) -> str:
    return f"class {name}:\n    def total(self) -> int:\n        return 1\n"


def _shop(folder: Path) -> Graph:
    """A clean engineering graph made current on a shop of one class a file, as a session's graph is."""
    for path in [_FIRST, *_CHECKED]:
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(_class(Path(path).stem.capitalize()), encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    graph.reads.current(False)
    return graph


class _ChecksJoinedHoldingReads:
    """A refresh of the cart's file in a worker on a thread of its own, and while its worker builds, a check of each of
    the till's and the basket's files, each on a thread of its own holding the graph's reads as it checks."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made(prefix="joined-check-holding-reads-"))
        self.graph = _shop(self.folder)
        (self.folder / _FIRST).write_text(_class("Trolley"), encoding="utf-8")
        first = self._started(lambda: self._refreshed(_FIRST))
        self.worker_started = self._until(lambda: self.graph.build.running_apart, _WAIT_SECONDS)
        for path, name in zip(_CHECKED, ("Register", "Bag")):
            (self.folder / path).write_text(_class(name), encoding="utf-8")
        checks = [self._started(lambda path=path: self._checked_holding_reads(path)) for path in _CHECKED]
        self.both_waited_for_worker = self._until(lambda: len(self.graph.build.worker_waiters) >= len(_CHECKED), _WAIT_SECONDS)
        first.join(_WAIT_SECONDS)
        ends = time.monotonic() + _END_SECONDS
        for check in checks:
            check.join(max(0.0, ends - time.monotonic()))
        self.checks_ended = not any(check.is_alive() for check in checks)
        self.reads_free = self.checks_ended and not self.graph.reads.changing.is_held_elsewhere

    def _refreshed(self, path: str) -> None:
        self.graph.reads.refreshed([str(self.folder / path)], self._checked_file(path), apart=True, joins=True)

    def _checked_holding_reads(self, path: str) -> None:
        """Check path as a session's check of a changed artifact does: take the graph's reads once they are free, hold
        them for the whole check, and refresh the file in a refresh that joins the others waiting."""
        changing = self.graph.reads.changing
        self._until(changing.take_if_free, _WAIT_SECONDS)
        try:
            self._refreshed(path)
        finally:
            changing.release()

    def _checked_file(self, path: str) -> Path:
        return self.folder / ".sessions" / f"{Path(path).stem}-edited-graph.json"

    @staticmethod
    def _started(target) -> threading.Thread:
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        return thread

    @staticmethod
    def _until(happened, seconds: float) -> bool:
        ends = time.monotonic() + seconds
        while not happened():
            if time.monotonic() > ends:
                return False
            time.sleep(_LOOK_SECONDS)
        return True

    @property
    def classes(self) -> set[str]:
        return {node.name for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

    def leave(self) -> None:
        self.graph.build.stop_worker()
        shutil.rmtree(self.folder, ignore_errors=True)


with description("two after-edit checks holding the graph's reads, joining one refresh built in a worker while another refresh has the worker") as self:
    with before.all:
        self.run = _ChecksJoinedHoldingReads()

    with after.all:
        self.run.leave()

    with it("should start the first refresh's worker"):
        expect(self.run.worker_started).to(be_true)

    with it("should have both checks wait for the worker, joined"):
        expect(self.run.both_waited_for_worker).to(be_true)

    with it("should end both checks"):
        expect(self.run.checks_ended).to(be_true)

    with it("should leave the graph's reads free"):
        expect(self.run.reads_free).to(be_true)

    with it("should hold every file as it is now"):
        expect(self.run.classes).to(equal({"Trolley", "Register", "Bag"}))
