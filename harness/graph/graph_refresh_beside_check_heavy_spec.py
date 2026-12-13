"""An after-edit check's refresh of a code file, built in a real worker process, with another call's refresh of another
file made while the worker builds: the check lets the graph's reads go while its worker runs, so the other refresh is
answered at once rather than after the build, and the graph holds both files as they are now once the check takes its
worker's answer (card efe516485ccf, where a graph.refresh of ux.json waited over ten minutes behind such checks)."""

import shutil
import threading
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CHECKED = "shop/cart.py"
_REFRESHED = "shop/till.py"
_WAIT_SECONDS = 120


def _class(name: str) -> str:
    return f"class {name}:\n    def total(self) -> int:\n        return 1\n"


def _shop(folder: Path) -> Graph:
    """A clean engineering graph made current on a shop of two classes, one a file, as a session's graph is."""
    for path, name in ((_CHECKED, "Cart"), (_REFRESHED, "Till")):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(_class(name), encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    graph.reads.current(False)
    return graph


class _CheckBesideRefresh:
    """The check after an edit of the cart's file, refreshed in a worker on a thread of its own, and while its worker
    builds, a refresh of the till's file, changed by another edit, made on this thread."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refresh-beside-check-"))
        self.graph = _shop(self.folder)
        (self.folder / _CHECKED).write_text(_class("Trolley"), encoding="utf-8")
        check = threading.Thread(target=self._checked, daemon=True)
        check.start()
        self.worker_started = self._worker_started()
        (self.folder / _REFRESHED).write_text(_class("Register"), encoding="utf-8")
        self.graph.reads.refresh([str(self.folder / _REFRESHED)], apart=False, checks=False)
        self.answered_while_building = self.graph.build.running_apart and check.is_alive()
        check.join(_WAIT_SECONDS)
        self.check_ended = not check.is_alive()

    def _checked(self) -> None:
        self.graph.reads.refreshed([str(self.folder / _CHECKED)], self.folder / ".sessions" / "edited-graph.json", apart=True, joins=True)

    def _worker_started(self) -> bool:
        ends = time.monotonic() + _WAIT_SECONDS
        while not self.graph.build.running_apart:
            if time.monotonic() > ends:
                return False
            time.sleep(0.01)
        return True

    @property
    def classes(self) -> set[str]:
        return {node.name for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

    def leave(self) -> None:
        self.graph.build.stop_worker()
        shutil.rmtree(self.folder, ignore_errors=True)


with description("an after-edit check's refresh built in a worker, with another call's refresh made while it builds") as self:
    with before.all:
        self.run = _CheckBesideRefresh()

    with after.all:
        self.run.leave()

    with it("should start the check's worker"):
        expect(self.run.worker_started).to(equal(True))

    with it("should answer the other refresh while the worker builds"):
        expect(self.run.answered_while_building).to(equal(True))

    with it("should end the check"):
        expect(self.run.check_ended).to(equal(True))

    with it("should hold both files as they are now"):
        expect(self.run.classes).to(equal({"Trolley", "Register"}))
