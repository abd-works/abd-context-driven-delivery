"""A graph's kept worker stopped for having no order, in a real worker process, then started again by the next order,
which it answers on the same graph (card c890c6a84557)."""

import shutil
import time
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.graph.idle_worker import IDLE_WORKER_SECONDS
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "shop/cart.py"


def _class(name: str) -> str:
    return f"class {name}:\n    def total(self) -> int:\n        return 1\n"


class _StoppedThenOrdered:
    """A Clean Engineering graph of a shop, refreshed in its kept worker; the worker stopped once the idle time has
    passed with no order; then the cart's class renamed and refreshed in a worker again."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made(prefix="idle-worker-"))
        (self.folder / _CART).parent.mkdir(parents=True, exist_ok=True)
        (self.folder / _CART).write_text(_class("Cart"), encoding="utf-8")
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.graph.reads.open(self.folder)
        self.graph.reads.current(False)
        self.graph.reads.refresh([str(self.folder / _CART)], apart=True)
        worker = self.graph.build._worker
        self.generation_before = worker.generation
        self.stopped = self.graph.build._idle.stop_if_idle(time.monotonic() + IDLE_WORKER_SECONDS)
        self.alive_after_stop = worker.is_alive
        (self.folder / _CART).write_text(_class("Trolley"), encoding="utf-8")
        self.graph.reads.refresh([str(self.folder / _CART)], apart=True)
        self.generation_after = worker.generation
        self.alive_after_order = worker.is_alive

    @property
    def classes(self) -> set[str]:
        return {node.name for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

    def leave(self) -> None:
        self.graph.build.stop_worker()
        shutil.rmtree(self.folder, ignore_errors=True)


with description("a graph's kept worker stopped for having no order, then given an order") as self:
    with before.all:
        self.run = _StoppedThenOrdered()

    with after.all:
        self.run.leave()

    with it("was stopped"):
        expect(self.run.alive_after_stop).to(equal(False))

    with it("is started again as a worker of a new generation"):
        expect(self.run.generation_after).to(equal(self.run.generation_before + 1))

    with it("runs again once it has answered"):
        expect(self.run.alive_after_order).to(be_true)

    with it("answers the order on the same graph"):
        expect(self.run.classes).to(contain("Trolley"))
