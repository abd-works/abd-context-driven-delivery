"""A graph's kept worker stopped for having no order by the process's own thread looking for idle workers, in a real
worker process, then started again by the next order, which it answers on the same graph (cards c890c6a84557,
c293e45a0c72)."""

import shutil
import time
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import after, before, description, it

from harness.graph import idle_worker
from harness.graph.graph import Graph
from harness.graph.idle_worker import IdleWorkers
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "shop/cart.py"
# A short idle time, looked at often, so the real thread stops the worker within the example.
_IDLE_SECONDS = 1.0
_SECONDS_BETWEEN_LOOKS = 0.1
# How long the example waits for the thread to stop the worker before it says it never did.
_SECONDS_TO_STOP_AT_MOST = 15.0


def _class(name: str) -> str:
    return f"class {name}:\n    def total(self) -> int:\n        return 1\n"


def _until_stopped(worker) -> bool:
    """Whether the worker stops within the time the thread is given."""
    deadline = time.monotonic() + _SECONDS_TO_STOP_AT_MOST
    while worker.is_alive:
        if time.monotonic() > deadline:
            return False
        time.sleep(_SECONDS_BETWEEN_LOOKS)
    return True


class _StoppedThenOrdered:
    """A Clean Engineering graph of a shop, refreshed in its kept worker, watched by a thread looking for idle workers
    with a short idle time; the worker stopped by that thread once the idle time has passed with no order; then the
    cart's class renamed and refreshed in a worker again."""

    def __init__(self) -> None:
        # The process's watcher, which every graph's idle stop is made with, swapped for one with a short idle time.
        self.watcher_before = idle_worker.IDLE_WORKERS
        self.watcher = IdleWorkers(_IDLE_SECONDS, _SECONDS_BETWEEN_LOOKS)
        idle_worker.IDLE_WORKERS = self.watcher
        self.folder = Path(SPEC_FOLDERS.made(prefix="idle-worker-"))
        (self.folder / _CART).parent.mkdir(parents=True, exist_ok=True)
        (self.folder / _CART).write_text(_class("Cart"), encoding="utf-8")
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.reads.open(self.folder)
        self.graph.reads.current(False)
        self.graph.reads.refresh([str(self.folder / _CART)], apart=True)
        worker = self.graph.build._worker
        self.generation_before = worker.generation
        self.alive_after_stop = not _until_stopped(worker)
        (self.folder / _CART).write_text(_class("Trolley"), encoding="utf-8")
        self.graph.reads.refresh([str(self.folder / _CART)], apart=True)
        self.generation_after = worker.generation
        self.alive_after_order = worker.is_alive

    @property
    def classes(self) -> set[str]:
        return {node.name for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

    def leave(self) -> None:
        self.graph.build.stop_worker()
        self.watcher.close()
        idle_worker.IDLE_WORKERS = self.watcher_before
        shutil.rmtree(self.folder, ignore_errors=True)


with description("a graph's kept worker stopped for having no order, then given an order") as self:
    with before.all:
        self.run = _StoppedThenOrdered()

    with after.all:
        self.run.leave()

    with it("was stopped by the thread looking for idle workers"):
        expect(self.run.alive_after_stop).to(equal(False))

    with it("is started again as a worker of a new generation"):
        expect(self.run.generation_after).to(equal(self.run.generation_before + 1))

    with it("runs again once it has answered"):
        expect(self.run.alive_after_order).to(be_true)

    with it("answers the order on the same graph"):
        expect(self.run.classes).to(contain("Trolley"))
