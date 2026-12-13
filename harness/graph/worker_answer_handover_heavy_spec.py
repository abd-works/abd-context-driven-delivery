"""A refresh built in a real worker process while an after-edit check's worker has answered but its check still waits
for the graph's reads, which the refresh's call holds: the kept worker now holds the check's answer, not the one the
graph took last, so the refresh starts from the graph itself instead of naming an answer the worker no longer holds
(card 2fc3793687e8, where graph.refresh failed with FileNotFoundError on answer-2.json while a story.move_before ran
beside it, and every such failure left the graph stale, so the next refresh read the whole graph, issue #186)."""

import shutil
import threading
import time
from pathlib import Path

from expects import be_none, equal, expect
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
    """A clean engineering graph made current on a shop of two classes, one a file, whose last refresh its kept worker
    answered, as a refresh that runs the rules is: the worker alone holds that answer, with no file on disk."""
    for path, name in ((_CHECKED, "Cart"), (_REFRESHED, "Till")):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(_class(name), encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    graph.reads.current(False)
    graph.reads.refresh([str(folder / _CHECKED)], apart=True)
    return graph


def _until(done, seconds: float = _WAIT_SECONDS) -> bool:
    """Whether done came true within seconds."""
    ends = time.monotonic() + seconds
    while not done():
        if time.monotonic() > ends:
            return False
        time.sleep(0.01)
    return True


class _RefreshWhileCheckWaits:
    """The check after an edit of the cart's file, refreshed in a worker on a thread of its own; once its worker has
    answered, while the check waits for the reads this thread holds, a refresh of the till's file, changed by another
    edit, built in the worker too."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made(prefix="worker-answer-handover-"))
        self.graph = _shop(self.folder)
        self.failure: Exception | None = None
        self.check_failure: Exception | None = None
        (self.folder / _CHECKED).write_text(_class("Trolley"), encoding="utf-8")
        check = threading.Thread(target=self._checked, daemon=True)
        check.start()
        turn = self.graph.build._worker_turn
        self.check_worker_started = _until(turn.locked)
        changing = self.graph.reads.changing
        with changing:
            self.check_worker_answered = _until(lambda: not turn.locked())
            (self.folder / _REFRESHED).write_text(_class("Register"), encoding="utf-8")
            try:
                self.graph.reads.refresh([str(self.folder / _REFRESHED)], apart=True)
            except Exception as failure:  # noqa: BLE001 - the examples check what the refresh raised
                self.failure = failure
        check.join(_WAIT_SECONDS)
        self.check_ended = not check.is_alive()

    def _checked(self) -> None:
        try:
            self.graph.reads.refreshed([str(self.folder / _CHECKED)], self.folder / ".sessions" / "edited-graph.json", apart=True, joins=True)
        except Exception as failure:  # noqa: BLE001 - the examples check what the check raised
            self.check_failure = failure

    @property
    def classes(self) -> set[str]:
        return {node.name for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

    def leave(self) -> None:
        self.graph.build.stop_worker()
        shutil.rmtree(self.folder, ignore_errors=True)


with description("a refresh built in a worker while an after-edit check whose worker answered waits for the reads") as self:
    with before.all:
        self.run = _RefreshWhileCheckWaits()

    with after.all:
        self.run.leave()

    with it("should have the check's worker answer before the refresh starts"):
        expect([self.run.check_worker_started, self.run.check_worker_answered]).to(equal([True, True]))

    with it("should refresh without failing"):
        expect(self.run.failure).to(be_none)

    with it("should take the check's answer, and read again the file the refresh changed meanwhile, without failing"):
        expect(self.run.check_failure).to(be_none)

    with it("should leave the graph fresh, so the next refresh reads only its files"):
        expect(self.run.graph.reads.stale_because).to(be_none)

    with it("should end the check"):
        expect(self.run.check_ended).to(equal(True))

    with it("should hold both files as they are now"):
        expect(self.run.classes).to(equal({"Trolley", "Register"}))
