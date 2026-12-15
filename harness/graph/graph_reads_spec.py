"""The refreshes a graph's reads carry out for the checks after each edit (``GraphReads.refreshed``): a check that
arrives while another refresh of the graph runs joins the next one, so a burst of edits costs one more build, not one
for each edit, and each check is still answered with the nodes of its own files."""

import json
import os
import shutil
import threading
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Callable, Iterator
from unittest.mock import PropertyMock, patch

from expects import be, be_a, be_empty, be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.file_texts import FileChangedOutside
from harness.graph.graph import Graph, PracticeRuleRun
from harness.graph.graph_build import BuildStep, BuildTask, GraphBuild
from harness.graph.graph_reads import GraphReads, RefreshedFiles
from harness.graph.load_scope import LoadScope
from harness.graph.render_stamps import RenderedBy
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedGraph
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.guidance.worked_session import NO_SESSION_OUTPUT, NoSessionOutput
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS


FIRST = "shop/cart.py"
WAITING = ["shop/till.py", "shop/basket.py", "shop/receipt.py"]
# The shop's module card, whose words are facts of its module in Clean Engineering.
SHOP_CARD = "shop/.context/module-context.md"


class HeldBuild:
    """A graph's build that counts each build it is asked to run, and each that reads files again (reads), and holds
    the first one until it is let go, as a worker that takes minutes over a large graph does; each build is then carried
    out as the graph's own build would."""

    def __init__(self, graph: Graph) -> None:
        self.runs = 0
        self.reads = 0
        self.started = threading.Event()
        self._let_go = threading.Event()
        build = graph.build
        runs = build.run

        def run(task, state=None) -> None:
            self.runs += 1
            self.reads += task.step is BuildStep.REFRESH
            if self.runs == 1:
                self.started.set()
                self._let_go.wait(10)
            runs(task, state)

        build.run = run

    def let_go(self) -> None:
        self._let_go.set()


class CountedLock:
    """A graph's ``changing`` lock that counts each time a caller asks for it, so a spec knows every check has arrived
    and waits on the lock before it lets the running build go."""

    def __init__(self, lock) -> None:
        self._lock = lock
        self._asked = 0
        self._counted = threading.Condition()

    def __enter__(self):
        with self._counted:
            self._asked += 1
            self._counted.notify_all()
        return self._lock.__enter__()

    def __exit__(self, *failure):
        return self._lock.__exit__(*failure)

    def __getattr__(self, name: str):
        """Every other part of the lock, such as whether this thread holds it, as the lock answers it."""
        return getattr(self._lock, name)

    def asked(self, times: int) -> None:
        """Wait until the lock has been asked for times times."""
        with self._counted:
            self._counted.wait_for(lambda: self._asked >= times, 10)


def shop(folder: Path) -> Graph:
    """A clean engineering graph loaded whole from a shop of one class a file."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    graph.scope = LoadScope(folder)
    graph.reads.load(True, False)
    return graph


def files_checked(checked: Path) -> set[str]:
    """The files the operations written at checked were read from. A class of another file is written there too when
    it holds a violation of a rule over the whole working copy, as each class of the shop does, since none is used."""
    return {node.file for node in SavedGraph.from_file(checked).practices["clean_engineering"].nodes if node.type == "Operation"}


def burst(graph: Graph, checked: Path, joins: bool) -> HeldBuild:
    """Refresh FIRST, and while its build runs, each of WAITING on a thread of its own, each check writing its own
    file's nodes to a file named for it; answer the build, once every refresh is answered."""
    build = HeldBuild(graph)
    lock = graph.reads.changing = CountedLock(graph.reads.changing)

    def refreshed(path: str) -> threading.Thread:
        thread = threading.Thread(target=graph.reads.refreshed, args=([path], checked / f"{Path(path).stem}.json"), kwargs={"joins": joins})
        thread.start()
        return thread

    first = refreshed(FIRST)
    build.started.wait(10)
    waiting = [refreshed(path) for path in WAITING]
    lock.asked(1 + len(WAITING))
    build.let_go()
    for thread in [first, *waiting]:
        thread.join(30)
    return build


class HeldWorkerBuild:
    """A graph's build whose first run has the graph's worker, with the graph's reads let go, until it is let go, as a
    check's build in a kept worker does while the worker reads for minutes (*WorkerBuild*); it counts each build it is
    asked to run, each that reads files again (reads), and each check that waits for the worker's turn."""

    def __init__(self, graph: Graph) -> None:
        self.runs = 0
        self.reads = 0
        self.started = threading.Event()
        self.waiting_for_worker = CountedLock(threading.Lock())
        self._let_go = threading.Event()
        build = graph.build
        runs = build.run
        waits = build.wait_for_worker

        def wait_for_worker() -> None:
            with self.waiting_for_worker:
                pass
            waits()

        def run(task, state=None) -> None:
            self.runs += 1
            self.reads += task.step is BuildStep.REFRESH
            if self.runs == 1:
                # No worker process runs here, so the first run takes the worker's turn as WorkerBuild does.
                reads, turn = graph.reads.changing, build._worker_turn
                with reads.let_go(), turn:
                    self.started.set()
                    self._let_go.wait(10)
            runs(task, state)

        build.run = run
        build.wait_for_worker = wait_for_worker

    def let_go(self) -> None:
        self._let_go.set()


def burst_behind_worker(graph: Graph, checked: Path) -> HeldWorkerBuild:
    """Refresh FIRST as an after-edit check whose build has the worker, and while it runs, each of WAITING as an
    after-edit check on a thread of its own; answer the build, once every refresh is answered."""
    build = HeldWorkerBuild(graph)

    def refreshed(path: str) -> threading.Thread:
        thread = threading.Thread(target=graph.reads.refreshed, args=([path], checked / f"{Path(path).stem}.json"), kwargs={"joins": True})
        thread.start()
        return thread

    first = refreshed(FIRST)
    build.started.wait(10)
    waiting = [refreshed(path) for path in WAITING]
    build.waiting_for_worker.asked(1 + len(WAITING))
    build.let_go()
    for thread in [first, *waiting]:
        thread.join(30)
    return build


class JoinedBuildLettingReadsGo(HeldWorkerBuild):
    """A graph's build whose first run has the graph's worker until it is let go, as *HeldWorkerBuild*'s does, and whose
    second run, the refresh the checks waiting behind it joined, lets the graph's reads go while it runs, as a check's
    build does while its kept worker reads: meanwhile it gives the other checks that joined it a moment to answer."""

    def __init__(self, graph: Graph) -> None:
        super().__init__(graph)
        self.answered: dict[str, bool] = {}
        self.others_answered = threading.Event()
        held = graph.build.run

        def run(task, state=None) -> None:
            if self.runs == 1:
                reads = graph.reads.changing
                with reads.let_go():
                    self.others_answered.wait(0.05)
            held(task, state)

        graph.build.run = run

    def answer(self, path: str, checked: Path) -> None:
        """Note whether the check of path finds its checked file written as it answers."""
        self.answered[path] = checked.is_file()
        if len(self.answered) >= len(WAITING):
            self.others_answered.set()


def burst_behind_joined_build(graph: Graph, checked: Path) -> JoinedBuildLettingReadsGo:
    """Refresh FIRST as an after-edit check whose build has the worker, and while it runs, each of WAITING as an
    after-edit check that joins the next refresh, whose build lets the reads go; answer the build, once every check
    has answered, with whether each found its checked file written as it answered."""
    build = JoinedBuildLettingReadsGo(graph)

    def refreshed(path: str) -> threading.Thread:
        file = checked / f"{Path(path).stem}.json"

        def check() -> None:
            graph.reads.refreshed([path], file, joins=True)
            if path != FIRST:
                build.answer(path, file)

        thread = threading.Thread(target=check)
        thread.start()
        return thread

    first = refreshed(FIRST)
    build.started.wait(10)
    waiting = [refreshed(path) for path in WAITING]
    build.waiting_for_worker.asked(1 + len(WAITING))
    build.let_go()
    for thread in [first, *waiting]:
        thread.join(30)
    return build


def burst_holding_reads(graph: Graph, checked: Path) -> list[threading.Thread]:
    """Refresh FIRST as an after-edit check whose build has the worker, and while it runs, each of WAITING as an
    after-edit check that holds the graph's reads for its whole check, as a session's check of a changed artifact does,
    and joins the next refresh, whose build lets the reads go; the threads of the checks, each given a few seconds to
    end once the build is let go."""
    build = JoinedBuildLettingReadsGo(graph)
    changing = graph.reads.changing

    def held_check(path: str) -> None:
        while not changing.take_if_free():
            time.sleep(0.001)
        try:
            graph.reads.refreshed([path], checked / f"{Path(path).stem}.json", joins=True)
        finally:
            changing.release()

    def started(target, *args) -> threading.Thread:
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()
        return thread

    first = started(graph.reads.refreshed, [FIRST], checked / "cart.json", False, True)
    build.started.wait(10)
    waiting = [started(held_check, path) for path in WAITING]
    build.waiting_for_worker.asked(1 + len(WAITING))
    build.let_go()
    for thread in [first, *waiting]:
        thread.join(3)
    return waiting


class SlowTurn:
    """A graph's worker turn that takes a moment before each taking, as a busy machine does: a call that lets the graph
    go while it takes the turn gives a call waiting for the graph that moment to take it."""

    def __init__(self, turn) -> None:
        self._turn = turn

    def acquire(self, blocking: bool = True) -> bool:
        time.sleep(0.2)
        return self._turn.acquire(blocking)

    def release(self) -> None:
        self._turn.release()

    def locked(self) -> bool:
        return self._turn.locked()

    @property
    def waiters(self) -> frozenset[int]:
        return self._turn.waiters

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *_failure) -> None:
        self.release()


def held_through_refresh(graph: Graph, checked: Path) -> list[str]:
    """Hold the graph's reads as an after-edit check does for the whole check, with another call waiting for them on a
    thread of its own, and refresh FIRST as the check's joined refresh, no build having the worker; what happened, in
    order: the other call taking the graph, and the check ending its refresh and letting the graph go."""
    happened: list[str] = []
    lock = graph.reads.changing = CountedLock(graph.reads.changing)
    graph.build._worker_turn = SlowTurn(graph.build._worker_turn)

    def other_call() -> None:
        with lock:
            happened.append("another call took the graph")

    with lock:
        other = threading.Thread(target=other_call)
        other.start()
        lock.asked(2)
        graph.reads.refreshed([FIRST], checked, joins=True)
        happened.append("the check refreshed and let the graph go")
    other.join(30)
    return happened


# Defect #129: each after-edit check refreshed its file in a build of its own, and a burst of edits queued one build for
# each behind the graph's lock; with the graph held over a whole checkout each build took minutes.
with description("a graph's after-edit refreshes") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="joined-refresh-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="joined-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that arrive while another refresh of the graph runs"):
        with before.all:
            self.build = burst(shop(self.folder / "joined"), self.checked / "joined", joins=True)

        with it("should cost one more read of the files, not one for each check"):
            expect(self.build.reads).to(equal(2))

        with it("should write the running check's file with the nodes of its own file"):
            expect(files_checked(self.checked / "joined" / "cart.json")).to(equal({FIRST}))

        with it("should write each waiting check's file with the nodes of its own file"):
            written = {path: files_checked(self.checked / "joined" / f"{Path(path).stem}.json") for path in WAITING}
            expect(written).to(equal({path: {path} for path in WAITING}))

    with context("that are refreshes no after-edit check asks for"):
        with before.all:
            self.build = burst(shop(self.folder / "apart"), self.checked / "apart", joins=False)

        with it("should cost a build for each refresh, as before"):
            expect(self.build.runs).to(equal(1 + len(WAITING)))

        with it("should write each refresh's file with the nodes of its own file"):
            written = {path: files_checked(self.checked / "apart" / f"{Path(path).stem}.json") for path in WAITING}
            expect(written).to(equal({path: {path} for path in WAITING}))

    # Issue #196: a check's build lets the graph's reads go while it waits for the worker, so each check that arrived
    # behind it took the reads, found no refresh waiting to join, and queued a build of its own for the worker: fifteen
    # checks waited minutes each behind one another.
    with context("that arrive while another check's build has the graph's worker"):
        with before.all:
            self.build = burst_behind_worker(shop(self.folder / "behind-worker"), self.checked / "behind-worker")

        with it("should cost one more read of the files, not one for each check"):
            expect(self.build.reads).to(equal(2))

        with it("should write each waiting check's file with the nodes of its own file"):
            written = {path: files_checked(self.checked / "behind-worker" / f"{Path(path).stem}.json") for path in WAITING}
            expect(written).to(equal({path: {path} for path in WAITING}))

    # Board's finding on card e5986fc226b9: thirteen checks of the scenario files one robot wrote failed with
    # FileNotFoundError reading their checked graphs: each joined a refresh another check had taken, whose build let
    # the reads go while its worker ran, so each found the refresh taken and read its file before it was written.
    with context("that joined a refresh whose build lets the graph's reads go while it runs"):
        with before.all:
            self.build = burst_behind_joined_build(shop(self.folder / "joined-reads-go"), self.checked / "joined-reads-go")

        with it("should find each waiting check's file written as its check answers"):
            expect(self.build.answered).to(equal({path: True for path in WAITING}))

    # Card 9dff947f583e: a check that joined a refresh another check carried out waited for it holding the reads it took
    # for its whole check, so the check carrying it out never took them back once its worker answered, and every call on
    # the live server's graph waited for ever.
    with context("that joined a refresh another check carries out, each holding the graph's reads for its whole check"):
        with before.all:
            self.checks = burst_holding_reads(shop(self.folder / "holding-reads"), self.checked / "holding-reads")

        with it("should end every check"):
            expect([check.is_alive() for check in self.checks]).to(equal([False] * len(WAITING)))

    # Card 58bd7c1e8cd8 (defect #135): a check holds the graph for the whole check, yet its joined refresh let the graph
    # go while it waited for the worker, though no build had it, and a call waiting for the graph took it then, so the
    # check waited out that call, as changed_artifact_spec's example of #135 did on a busy machine (3.3 s for 1 s).
    # Card 9eb5fa46b8a1 decided the other way: an edit goes ahead of after-edit checks, which every edit otherwise waited
    # out, about 24 s each on the cdd server, so the check gives way to every call waiting for the graph.
    with context("asked by a check that holds the graph, no build having the worker"):
        with before.all:
            self.happened = held_through_refresh(shop(self.folder / "held"), self.checked / "held.json")

        with it("should let the other call waiting for the graph take it before the check ends"):
            expect(self.happened).to(equal(["another call took the graph", "the check refreshed and let the graph go"]))


def counted(graph: Graph) -> HeldBuild:
    """The graph's builds counted, none held."""
    build = HeldBuild(graph)
    build.let_go()
    return build


# Ripple-3 (card 4879c4ec5400): the after-edit check refreshed its file, then each fidelity's validate refreshed the
# same file again, a second build as long as the first, which on a whole repository's graph took minutes.
# Card 2f5349326f11: screen.move_shown_to wrote its 32 links on another screen while a check's refresh held the graph's
# reads, and the nodes that refresh put in the graph, read before the move, showed none of them on that screen. Card
# a8f3f31312ab: a refresh on another thread dropped a story's scenarios while an edit added one.
with description("a graph's refresh in this process with an edit in place made on another thread") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="edit-waits-"))
        graph = shop(self.folder)
        build = HeldBuild(graph)
        refresh = threading.Thread(target=graph.reads.refresh, args=([str(self.folder / FIRST)],), kwargs={"apart": False, "checks": False})
        refresh.start()
        build.started.wait(10)
        self.made_after_let_go: list[bool] = []
        edit = threading.Thread(target=graph.reads.changed_in_place, args=([self.folder / WAITING[0]], lambda: self.made_after_let_go.append(build._let_go.is_set()) or True, ["clean_engineering"]))
        edit.start()
        edit.join(0.05)
        self.made_while_reading = bool(self.made_after_let_go)
        build.let_go()
        refresh.join(30)
        edit.join(30)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should not make the edit while the refresh reads"):
        expect(self.made_while_reading).to(equal(False))

    with it("should make the edit once the refresh reads on"):
        expect(self.made_after_let_go).to(equal([True]))


with description("a graph's refresh of a file its last refresh read") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refreshed-again-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="refreshed-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that is still as that refresh read it"):
        with before.all:
            graph = shop(self.folder / "same")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "first.json")
            graph.reads.refreshed([FIRST], self.checked / "again.json")

        with it("should build once"):
            expect(self.build.runs).to(equal(1))

        with it("should still write the nodes of the file at the second check's file"):
            expect(files_checked(self.checked / "again.json")).to(equal({FIRST}))

    with context("that was changed since"):
        with before.all:
            graph = shop(self.folder / "changed")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "changed-first.json")
            (self.folder / "changed" / FIRST).write_text("class Cart:\n    def paid(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.refreshed([FIRST], self.checked / "changed-again.json")

        with it("should read it again"):
            expect(self.build.runs).to(equal(2))

    with context("whose graph changed since in another file"):
        with before.all:
            graph = shop(self.folder / "other")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "other-first.json")
            graph.reads.refreshed([WAITING[0]], self.checked / "other-between.json")
            graph.reads.refreshed([FIRST], self.checked / "other-again.json")

        with it("should read it again"):
            expect(self.build.runs).to(equal(3))


class PracticeRoot:
    """What a practice has in a session that names one folder for it, root, and nothing for its fidelities: the Graph
    app reads the practice from there."""

    session = None

    def __init__(self, root: Path) -> None:
        self.folder = root

    def of_fidelity(self, fidelity) -> NoSessionOutput:
        return NO_SESSION_OUTPUT


def rooted_shop(folder: Path) -> Graph:
    """A clean engineering graph open on folder, its practice's session root the shop of one class a file under it."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    practice = next(practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering")
    practice.work_in(PracticeRoot(folder / "shop"))
    graph = Graph([practice])
    graph.reads.open(folder)
    return graph


# Ryder-3 (card e9f4527ff5f0): every open of the Graph app read every practice root again from scratch, which on a whole
# repository took minutes, though nothing under the roots had changed since the last open.
with description("a graph's load of its practices' session roots, made again") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="practice-roots-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with every file under the roots as the first load read it"):
        with before.all:
            graph = rooted_shop(self.folder / "same")
            self.build = counted(graph)
            graph.reads.practice_roots(False)
            self.again = graph.reads.practice_roots(False)
            self.held = {node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

        with it("should build once"):
            expect(self.build.runs).to(equal(1))

        with it("should say the graph holds the files as the first load read them"):
            expect(self.again.message).to(contain("as they are now"))

        with it("should still hold every class under the roots"):
            expect(self.held).to(equal({"Cart", "Till", "Basket", "Receipt"}))

    with context("with a file under the roots changed since"):
        with before.all:
            graph = rooted_shop(self.folder / "changed")
            self.build = counted(graph)
            graph.reads.practice_roots(False)
            (self.folder / "changed" / FIRST).write_text("class Cart:\n    def paid(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.practice_roots(False)

        with it("should read the roots again"):
            expect(self.build.runs).to(equal(2))

    with context("whose graph changed since in another read"):
        with before.all:
            graph = rooted_shop(self.folder / "other")
            self.build = counted(graph)
            graph.reads.practice_roots(False)
            graph.reads.refresh([FIRST], False)
            graph.reads.practice_roots(False)

        with it("should read the roots again"):
            expect(self.build.runs).to(equal(3))


def saved_shop(folder: Path, written_last: str | None = None, card_written_after: bool = False) -> None:
    """The shop of one class a file read whole by a graph made current on folder, which saves it with the manifest of
    the files it read, as a cdd server saves a session's graph; the file at written_last, when named, written a minute
    after the others, and the shop's module card two minutes after them when card_written_after."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    if written_last is not None:
        later = time.time() + 60
        os.utime(folder / written_last, (later, later))
    if card_written_after:
        card = folder / SHOP_CARD
        card.parent.mkdir(parents=True, exist_ok=True)
        card.write_text("# Shop\n\nThe shop's till and basket.\n", encoding="utf-8")
        latest = time.time() + 120
        os.utime(card, (latest, latest))
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open(folder)
    graph.reads.current(False)


def opened_again(folder: Path) -> Graph:
    """A graph made anew on folder, as a restarted cdd server makes it, holding the graph saved there as it was saved."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open_saved(folder)
    return graph


def classes_held(graph: Graph) -> set[str]:
    return {node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}


# Seen walking the Story UI, 2026-12-09: a cdd server restarted while the last one held edits it had not saved yet held
# the graph as it was saved, older than the files, and a view naming its practice read no file, so the map showed a
# story the files no longer held and the next edit refused the file as changed by hand.
with description("a graph opened again from the graph saved for its folder") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a file changed since it was saved"):
        with before.all:
            saved_shop(self.folder / "changed")
            (self.folder / "changed" / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph = opened_again(self.folder / "changed")
            graph.reads.current(False, ["clean_engineering"], [self.folder / "changed" / WAITING[0]])
            self.held = classes_held(graph)

        with it("should read the changed file the first time a view of its practice asks, whatever files it names"):
            expect(self.held).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with context("checked once for a view of its practice"):
        with before.all:
            saved_shop(self.folder / "checked")
            graph = opened_again(self.folder / "checked")
            graph.reads.current(False, ["clean_engineering"])
            self.build = counted(graph)
            graph.reads.current(False, ["clean_engineering"])

        with it("should read no file for the next view of it"):
            expect(self.build.runs).to(equal(0))

    with context("checked once for a view of its practice, then a file a view shows changed by hand and read again for it"):
        with before.all:
            folder = self.folder / "shown-by-hand"
            saved_shop(folder)
            graph = opened_again(folder)
            graph.reads.current(False, ["clean_engineering"])
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.read_changed_by_hand([folder / FIRST])
            self.held = classes_held(graph)

        with it("should read the file the view shows again, taking the hand edit"):
            expect(self.held).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with context("checked once for a view of its practice, then a file a view does not show changed by hand"):
        with before.all:
            folder = self.folder / "unshown-by-hand"
            saved_shop(folder)
            graph = opened_again(folder)
            graph.reads.current(False, ["clean_engineering"])
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.read_changed_by_hand([folder / WAITING[0]])
            self.held = classes_held(graph)

        with it("should hold the file as it read it"):
            expect(self.held).to(equal({"Cart", "Till", "Basket", "Receipt"}))

    with context("with a file its nodes wrote after it was read, then saved"):
        with before.all:
            saved_shop(self.folder / "written")
            graph = opened_again(self.folder / "written")
            self.written = self.folder / "written" / WAITING[1]
            graph.file_texts.write(self.written, ["class Basket:\n", "    def total(self) -> int:\n", "        return 2\n"])
            graph.save_json()
            self.again = opened_again(self.folder / "written")

        with it("should hold the file as the graph wrote it, not as a hand edit"):
            expect(self.again.file_texts.of(self.written)).to(equal(["class Basket:\n", "    def total(self) -> int:\n", "        return 2\n"]))

    with context("with a file it keeps that no practice reads, changed since it was saved"):
        with before.all:
            folder = self.folder / "unread"
            (folder / ".context").mkdir(parents=True)
            (folder / ".context" / "story-map.md").write_text("# (E) Sell Books\n\n## (S) Customer --> Add Book\n", encoding="utf-8")
            self.board = folder / ".context" / "story-map.whiteboard"
            self.board.write_text('{"elements": {}}\n', encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.reads.open(folder)
            stories.reads.current(False)
            # Written by a server whose save of the graph after the write was lost, as a restart can lose it.
            self.board.write_bytes(b'{"elements": {"story.user.1": {}}}\n')
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should hold the file as it is now, since no node of the graph was read from it"):
            expect(self.again.file_texts.of(self.board)).to(equal(['{"elements": {"story.user.1": {}}}\n']))

    # Card 2090e6dd0d45: once a refresh of a story map's drawing read nothing more (card 1fe90e0e984f), an edit wrote
    # over a cell drawn by hand there, and a change replayed onto it no longer waited for graph.synch.
    with context("with the drawing of its story map, changed by hand since it was saved"):
        with before.all:
            folder = self.folder / "drawn"
            (folder / ".context").mkdir(parents=True)
            text = "# (E) Sell Books\n\n## (S) Customer --> Add Book\n"
            (folder / ".context" / "story-map.md").write_text(text, encoding="utf-8")
            formats = PRACTICE_CATALOGUE.create("stories").formats
            self.drawing = folder / ".context" / "story-map.drawio"
            self.drawing.write_text(formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text)), encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.reads.open(folder)
            stories.reads.current(False)
            stories.save_json()
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", '<mxCell id="by-hand" value="drawn by hand" vertex="1" parent="1"/></root>'), encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should refuse it as a hand edit, since the graph's story map is drawn there"):
            expect(lambda: self.again.file_texts.of(self.drawing)).to(raise_error(FileChangedOutside))

    # Card 264a2f807953: the render stamps were held only in memory, so after a restart no UX drawing was listed at its
    # fidelity until a render drew it again, and a drawing changed by hand while no server ran was written over.
    with context("with a drawing a UX render wrote, then saved"):
        with before.all:
            folder = self.folder / "stamped"
            self.drawing, self.changed = stamped_and_saved(folder)
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should list the drawing at the fidelity whose render wrote it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should refuse a write over a drawing changed by hand while no server ran"):
            expect(lambda: self.again.render_stamps.write(self.changed, "<mxfile/>\n")).to(raise_error(FileChangedOutside))

    # Card 24d58cf0409a: the stamps were saved inside the manifest, so a save with none, as after the graph's overlays
    # changed or calls changed files while it was read whole, wrote no stamps and dropped the file's.
    with context("with a drawing a UX render wrote, then saved, then opened and saved again by a graph that keeps no manifest"):
        with before.all:
            folder = self.folder / "stamped-no-manifest"
            self.drawing, _ = stamped_and_saved(folder)
            opened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            opened.reads.open_saved(folder)
            opened.manifest = None
            opened.save_json()
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should list the drawing at the fidelity whose render wrote it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

    # Card 24d58cf0409a: a graph that rendered a drawing before it read the saved graph saved only its own stamp,
    # dropping every other drawing's.
    with context("with a drawing a UX render wrote, then saved, and another a new graph rendered and saved before it read the saved graph"):
        with before.all:
            folder = self.folder / "stamped-before-read"
            self.drawing, _ = stamped_and_saved(folder)
            self.other = (folder / "ux" / "checkout.drawio").resolve()
            early = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            early.reads.open(folder)
            early.render_stamps.write(self.other, "<mxfile/>\n", RenderedBy("ux", "mockup"))
            early.save_json()
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should list the drawing the saved graph's stamp says a render wrote"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should list the drawing the new graph rendered"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.other)).to(equal("mockup"))

    # Card 9fc3aeeed014: a graph read whole again because its key differs, as after an upgrade that saves graphs in a new
    # shape, never took the saved manifest, so no stamp was restored and its first stamp's save dropped the others. The
    # stamps say what is on disk, not what the graph was made under, so those whose drawing still matches are kept.
    with context("with a drawing a UX render wrote, then saved in an older shape, as before an upgrade"):
        with before.all:
            folder = self.folder / "stamped-outdated"
            self.drawing, self.changed = stamped_and_saved(folder)
            saved = folder / ".context" / "graph.json"
            # The server that saved it is gone before the upgrade, so it writes no change of its own over the file.
            UNSAVED_GRAPHS.save_before_reading(saved)
            document = json.loads(saved.read_text(encoding="utf-8"))
            document["version"] = SAVED_SHAPE_VERSION - 1
            saved.write_text(json.dumps(document), encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)
            self.rebuilt = self.again.reads.current(False)

        with it("should read the whole graph again, since the saved graph is in another shape"):
            expect(self.rebuilt).not_to(equal(None))

        with it("should list the drawing at the fidelity a saved stamp says rendered it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should keep no stamp of a drawing changed by hand while no server ran"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.changed)).to(equal(None))

    with context("with a drawing a UX render wrote, then saved, and loaded by a graph that reads another practice too"):
        with before.all:
            folder = self.folder / "stamped-loaded"
            self.drawing, self.changed = stamped_and_saved(folder)
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])
            self.again.reads.open(folder)
            self.loaded = self.again.reads.load(False, False)

        with it("should read the whole graph again, since the saved graph holds other practices"):
            expect(self.loaded.rebuilt_because).not_to(equal(""))

        with it("should list the drawing at the fidelity a saved stamp says rendered it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should keep no stamp of a drawing changed by hand while no server ran"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.changed)).to(equal(None))

    # Card 84a709f18acd: text written over the drawing that is no drawing at all was refused as a hand edit to keep, so a
    # synch said the drawing was changed by hand rather than that it cannot be read.
    with context("with the drawing of its story map written over by hand with text that is not a drawing"):
        with before.all:
            folder = self.folder / "overwritten"
            (folder / ".context").mkdir(parents=True)
            text = "# (E) Sell Books\n\n## (S) Customer --> Add Book\n"
            (folder / ".context" / "story-map.md").write_text(text, encoding="utf-8")
            formats = PRACTICE_CATALOGUE.create("stories").formats
            self.drawing = folder / ".context" / "story-map.drawio"
            self.drawing.write_text(formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text)), encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.reads.open(folder)
            stories.reads.current(False)
            stories.save_json()
            self.drawing.write_text("not a drawing", encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.reads.open_saved(folder)

        with it("should hold its text as it is, keeping no hand edit, so the write refuses it as a drawing that cannot be read"):
            expect(self.again.file_texts.of(self.drawing)).to(equal(["not a drawing"]))


SELL_BOOKS_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
SELL_BOOKS_THIN_SLICE = "# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Stories in this increment:**\n\n- *Place Order*\n"


def stamped_and_saved(folder: Path) -> tuple[Path, Path]:
    """A story map's graph saved in folder after a UX mockup render wrote two drawings, the second then changed by hand
    while no server ran: the two drawings, each by its whole path."""
    (folder / ".context").mkdir(parents=True)
    (folder / ".context" / "story-map.md").write_text("# (E) Sell Books\n\n## (S) Customer --> Add Book\n", encoding="utf-8")
    drawing = (folder / "ux" / "book-details.drawio").resolve()
    drawing.parent.mkdir(parents=True)
    changed = (folder / "ux" / "cart.drawio").resolve()
    stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
    stories.reads.open(folder)
    stories.reads.current(False)
    stories.render_stamps.write(drawing, "<mxfile/>\n", RenderedBy("ux", "mockup"))
    stories.render_stamps.write(changed, "<mxfile/>\n", RenderedBy("ux", "mockup"))
    stories.save_json()
    # The server that saved it is gone, so it writes no change it still holds over what a later graph saves there.
    UNSAVED_GRAPHS.save_before_reading(folder / ".context" / "graph.json")
    stamp = os.stat(changed).st_mtime_ns + 1_000_000_000
    changed.write_text('<mxfile id="by-hand"/>\n', encoding="utf-8")
    os.utime(changed, ns=(stamp, stamp))
    return drawing, changed


def stories_read(folder: Path) -> Graph:
    """A Stories graph read whole and checked from folder, holding a story map and no thin slice, as the cdd server holds
    a session's graph once a view of the story map has asked for it."""
    (folder / ".context").mkdir(parents=True)
    (folder / ".context" / "story-map.md").write_text(SELL_BOOKS_MAP, encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
    graph.reads.open(folder)
    graph.reads.current(False)
    graph.reads.current(False, ["stories"])
    return graph


def increments_held(graph: Graph) -> list[str]:
    return [node.name for node in graph.practices.named("stories").reading.in_graph.nodes("Increment")]


# Card 641b33513776: a thin slice created by hand after the graph read the folder without one was never read, since a
# file the manifest never kept was taken as not changed since read, so the Story UI's Increment View showed only
# UNASSIGNED until a graph.synch or an edit.
with description("a graph's read of the files a view shows, one of them created by hand after the graph read its folder") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="created-by-hand-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a thin slice written beside the story map, which the graph read without one"):
        with before.all:
            folder = self.folder / "thin-slice"
            graph = stories_read(folder)
            self.before = increments_held(graph)
            thin_slice = folder / ".context" / "thin-slice.md"
            thin_slice.write_text(SELL_BOOKS_THIN_SLICE, encoding="utf-8")
            self.read = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", thin_slice])
            self.after = increments_held(graph)
            self.build = counted(graph)
            self.read_again = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", thin_slice])

        with it("should hold no increment before the thin slice is written"):
            expect(self.before).to(equal([]))

        with it("should read the new file"):
            expect(self.read).to(equal(True))

        with it("should hold the thin slice's increments"):
            expect(self.after).to(equal(["Walking Skeleton"]))

        with it("should find nothing changed the next time the view shows it unchanged"):
            expect(self.read_again).to(equal(False))

        with it("should build nothing the next time the view shows it unchanged"):
            expect(self.build.runs).to(equal(0))

    with context("with a file no practice reads written beside the story map"):
        with before.all:
            folder = self.folder / "unread"
            graph = stories_read(folder)
            notes = folder / ".context" / "notes.txt"
            notes.write_text("Nothing a practice reads.\n", encoding="utf-8")
            self.build = counted(graph)
            self.read = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", notes])

        with it("should find nothing changed"):
            expect(self.read).to(equal(False))

        with it("should build nothing"):
            expect(self.build.runs).to(equal(0))


# #210: a warm read opening a saved graph of 214 MB settled the heap after it with a whole collection, which walked
# every object of the cdd server for over a second while every call waited for the interpreter.
with description("a graph opened from the graph saved for its folder, as a warm read opens it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-settled-"))
        saved_shop(self.folder)
        self.settles: list[str] = []
        patches = [
            patch.object(SETTLED_HEAP, "settle", lambda: self.settles.append("whole")),
            patch.object(SETTLED_HEAP, "settle_new", lambda: self.settles.append("new")),
            patch.object(SETTLED_HEAP, "settle_held", lambda: self.settles.append("held")),
            patch("harness.graph.graph_build.NODES_WORTH_SETTLING", 0),
        ]
        for each in patches:
            each.start()
        try:
            opened_again(self.folder)
        finally:
            for each in patches:
                each.stop()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should settle what it restored without walking the heap"):
        expect(self.settles).to(equal(["held"]))


def first_order_starts_from(graph: Graph) -> str:
    """The file the order of graph's next refresh in a worker starts from; empty when the order holds the graph written
    in."""
    return graph.build._order(BuildTask(BuildStep.REFRESH), None).state_file


# Card 2f5349326f11: the first check after a start wrote the whole graph the server had just opened into the worker's
# order, 2.8 s of the server's turn on this repository, though its saved file held exactly that graph.
with description("a graph opened from the graph saved for its folder, whose next refresh runs in a worker") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-sends-saved-"))
        saved_shop(self.folder)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    # The order names a hard link to the saved file in the graph's answers folder, which keeps the bytes this server
    # opened when another server saves the shared file again (#225).
    with it("should send the worker its saved file rather than the graph written into the order"):
        graph = opened_again(self.folder)
        expect(os.path.samefile(first_order_starts_from(graph), graph.saved_file.path)).to(equal(True))

    with context("that changed since it was opened, by a change no file read again accounts for"):
        with it("should send the worker the graph written into the order"):
            graph = opened_again(self.folder)
            graph.build.changed()
            expect(first_order_starts_from(graph)).to(equal(""))

    with context("that changed since it was opened, then was saved"):
        with it("should send the worker its saved file as saved again"):
            graph = opened_again(self.folder)
            graph.build.changed()
            graph.save_json()
            expect(os.path.samefile(first_order_starts_from(graph), graph.saved_file.path)).to(equal(True))


def warm_refreshes(graph: Graph) -> list[tuple[BuildTask, list[Path]]]:
    """Each build graph's worker is given as graph's reads warm it (``GraphReads.warm_worker``), with the files it names,
    the builds themselves left out, as a spec of when and what the warm reads."""
    runs: list[tuple[BuildTask, list[Path]]] = []
    with patch.object(graph.build, "run", side_effect=lambda task, state=None: runs.append((task, list(graph.scope.named or [])))):
        graph.reads.warm_worker()
    return runs


# Card 2f5349326f11: the first check after a start made the worker's graph from the saved file and read with every cache
# cold, about 13 s on this repository against about 3 s for the check after it; a start now warms the worker first.
with description("a graph opened from the graph saved for its folder, as a start opens it, warming its worker") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-warms-"))
        saved_shop(self.folder, written_last=WAITING[0])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should refresh in a worker the file its practice read that was written last"):
        runs = warm_refreshes(opened_again(self.folder))
        expect([named for _, named in runs]).to(equal([[(self.folder / WAITING[0]).resolve()]]))

    with it("should run the rules on it, as a check after an edit does"):
        task, _ = warm_refreshes(opened_again(self.folder))[0]
        expect((task.step, task.apart, task.checks)).to(equal((BuildStep.REFRESH, True, True)))

    with it("should let the graph's reads go while the worker reads, as a check does"):
        task, _ = warm_refreshes(opened_again(self.folder))[0]
        expect(task.lets_reads_go).to(equal(True))

    # The warm reads its file again unchanged, so a reading that works out only what a refresh changed would work out
    # nothing and keep its answers cold: the first body edit after a start compared every operation of this repository's
    # code with every part's answers empty, 1.8 s against 0.45 s for the edit after it.
    with it("should say it warms, sent to the worker with its order, so each reading works out all it keeps"):
        task, _ = warm_refreshes(opened_again(self.folder))[0]
        expect(BuildTask.from_document(task.document).warms).to(equal(True))

    # A start warmed Clean Engineering on the module card or model document written last, so the first check of a code
    # file after it still parsed and compared code with every cache cold.
    with context("whose module card was written after its code"):
        with it("should refresh the code file written last, so the caches of the code's check warm"):
            folder = Path(SPEC_FOLDERS.made(prefix="opened-warms-card-"))
            try:
                saved_shop(folder, written_last=WAITING[0], card_written_after=True)
                runs = warm_refreshes(opened_again(folder))
                expect([named for _, named in runs]).to(equal([[(folder / WAITING[0]).resolve()]]))
            finally:
                shutil.rmtree(folder, ignore_errors=True)

    with context("that changed since it was opened, as a call's build does"):
        with it("should warm nothing, since that build gave the worker the graph"):
            graph = opened_again(self.folder)
            graph.build.changed()
            expect(warm_refreshes(graph)).to(equal([]))

    with context("opened on a folder no graph was saved for"):
        with it("should warm nothing, since a whole read gives the worker the graph"):
            empty = Path(SPEC_FOLDERS.made(prefix="opened-warms-none-"))
            try:
                expect(warm_refreshes(opened_again(empty))).to(equal([]))
            finally:
                shutil.rmtree(empty, ignore_errors=True)


# Card 2f5349326f11: a validate of the session's graph wrote the graph this process held to its saved file and parsed
# the file back, about three seconds of a five-second validate on this repository.
with description("a graph read as this process holds it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="read-held-"))
        saved_shop(self.folder / "shop")

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that holds the whole working copy as the read it was saved from left it"):
        with it("should answer what the read finds in the graph it holds"):
            graph = opened_again(self.folder / "shop")
            expect(graph.reads.read_held(classes_held)).to(equal({Path(path).stem.capitalize() for path in [FIRST, *WAITING]}))

    with context("that holds nothing, as one opened on a folder no graph was saved for"):
        with it("should answer nothing, so the caller reads the saved file"):
            empty = self.folder / "empty"
            empty.mkdir()
            expect(opened_again(empty).reads.read_held(classes_held)).to(equal(None))


def overlays_kept(folder: Path) -> tuple[list[str], list[str]]:
    """The names of the overlays the graph saved for folder applied, and of those its manifest says it was read with."""
    saved = SavedGraph.from_file(folder / ".context" / "graph.json")
    return [Path(path).name for path in saved.overlays], [Path(path).name for path in saved.manifest.graph_key.overlays]


# Card c68d1011c2f3: a session laid its pattern overlays on the graph it opened from a graph saved with none, which kept
# the manifest of the read with none; the next save wrote both, so every cdd server restarted after it found its manifest
# made with other overlays and read the whole repository again, for minutes, each time.
with description("a graph opened again from the graph saved for its folder, then given other pattern overlays") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="overlaid-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("as a session lays its own on"):
        with before.all:
            saved_shop(self.folder / "laid-on")
            self.graph = opened_again(self.folder / "laid-on")
            self.graph.overlays = ["cdd_architecture"]

        with it("should no longer hold what its manifest says it was read from"):
            expect(self.graph.reads.holds_whole_read).to(equal(False))

        with context("then saved before anything reads it"):
            with before.all:
                self.graph.reads.save_whole()

            with it("should leave the saved graph as it was saved, with the overlays its manifest names"):
                expect(overlays_kept(self.folder / "laid-on")).to(equal(([], [])))

    with context("made current"):
        with before.all:
            saved_shop(self.folder / "current")
            graph = opened_again(self.folder / "current")
            graph.overlays = ["cdd_architecture"]
            graph.reads.current(False)
            self.kept = overlays_kept(self.folder / "current")
            again = opened_again(self.folder / "current")
            again.overlays = ["cdd_architecture"]
            self.build = counted(again)
            again.reads.current(False)

        with it("should save the overlays with a manifest made with them"):
            expect(self.kept).to(equal((["cdd_architecture"], ["cdd_architecture"])))

        with it("should read nothing when opened again with the same overlays"):
            expect(self.build.runs).to(equal(0))


class ReplayedLog:
    """A graph's Change Log replay made to stand for one whose changes wait on the shop's practice, which loads a node
    of it as each change is replayed, as a story map's change loads the map (``current_of``): how many builds ran while
    the replay ran, and which classes the replay found."""

    def __init__(self, graph: Graph) -> None:
        self.builds_while_replaying = 0
        self.found: set[str] = set()
        build = counted(graph)
        graph.files_behind_on_log = lambda: {"clean_engineering": [Path(graph.scope.folder) / FIRST]}

        def replayed() -> None:
            before = build.runs
            graph.reads.current(False, ["clean_engineering"])
            self.builds_while_replaying = build.runs - before
            self.found = classes_held(graph)

        graph.replayed_from_log = replayed


# Card 0e0b37790f77: a node tool's load after a cdd server restart replayed the Change Log, and each change it replayed
# loaded its story map, which made the graph current again from inside the replay: the story practice, unchecked since
# the restart, read its changed files in the cdd server's own process while the tool's call waited minutes.
with description("a graph opened again from the graph saved for its folder, replaying its Change Log as a view of another practice loads it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-again-"))
        saved_shop(self.folder)
        (self.folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
        graph = opened_again(self.folder)
        self.replay = ReplayedLog(graph)
        graph.reads.current(False, ["ux"])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read nothing while the replay runs"):
        expect(self.replay.builds_while_replaying).to(equal(0))

    with it("should replay against the files of the practice its changes wait on as they are now"):
        expect(self.replay.found).to(equal({"Trolley", "Till", "Basket", "Receipt"}))


# Card 9eb5fa46b8a1: the first edit after a restart read every changed file of each practice with a change waiting on the
# log before it replayed the log, over a minute in the graph's worker on this repository.
with description("a graph opened again by a chat's call, two of its files changed since it was saved, a change waiting on the log in one") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-for-chat-"))
        saved_shop(self.folder)
        for path, name in ((FIRST, "Trolley"), (WAITING[0], "Register")):
            (self.folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
        graph = opened_again(self.folder)
        self.put_off: list[str] = []
        graph.reads.put_off.add = lambda paths, **options: self.put_off.extend(Path(path).name for path in paths)
        self.replay = ReplayedLog(graph)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
            graph.reads.current(False, ["ux"])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should replay against the file the change was made in as it is now, the other as it was saved"):
        expect(self.replay.found).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with it("should read the other file after the call is answered"):
        expect(self.put_off).to(equal(["till.py"]))


def opened_by_names(folder: Path) -> Graph:
    """A clean engineering graph opened by names on a shop of one class a file, its module card the only file read."""
    for path in [FIRST, *WAITING]:
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {Path(path).stem.capitalize()}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    (folder / SHOP_CARD).parent.mkdir(parents=True, exist_ok=True)
    (folder / SHOP_CARD).write_text("# Shop\n\n## Purpose\n\nSells things.\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open_names(folder)
    return graph


# Card 68a06042552d (issue #238): on a graph opened by names, a story change replayed from the Change Log loaded the
# story map, whose view made the session's graph current again from inside the replay and read every file it shows,
# 27 s of a node edit's 1 s.
with description("a graph opened by names, replaying its Change Log as a node edit loads it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-by-names-"))
        graph = opened_by_names(self.folder)
        graph.files_behind_on_log = lambda: {"clean_engineering": [self.folder / FIRST]}
        build = counted(graph)
        self.builds_while_replaying = None

        def replayed() -> None:
            before = build.runs
            graph.reads.current(False, ["clean_engineering"], [self.folder / WAITING[0]])
            self.builds_while_replaying = build.runs - before

        graph.replayed_from_log = replayed
        graph.reads.current(False, ["clean_engineering"], [self.folder / FIRST])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read nothing while the replay runs"):
        expect(self.builds_while_replaying).to(equal(0))


class NestedBuilds:
    """A graph's builds, each noted with how many builds were running when it began, and the files other calls changed
    while the first ran, as an edit made beside a worker's build notes them (``read_again_after_build``)."""

    def __init__(self, graph: Graph, changed_meanwhile: list[Path]) -> None:
        self.started: list[tuple[int, BuildTask]] = []
        self._running = 0
        build = graph.build
        runs, noted = build.run, build.read_again_after_build
        self._changed = list(changed_meanwhile)

        def run(task, state=None) -> None:
            self.started.append((self._running, task))
            self._running += 1
            try:
                runs(task, state)
            finally:
                self._running -= 1

        def read_again_after_build() -> list[Path]:
            changed, self._changed = self._changed, []
            return [*noted(), *changed]

        build.run = run
        build.read_again_after_build = read_again_after_build


# Card b1069f11a6e8: the files other calls changed while a refresh's worker built were read again by a refresh nested
# inside it, on the server's thread, which for a validate linked every call over the code index while chats waited.
with description("a graph's refresh whose worker build other calls changed files beside") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="changed-meanwhile-"))
        graph = shop(self.folder)
        self.builds = NestedBuilds(graph, [self.folder / WAITING[0]])
        graph.reads.refresh([FIRST], apart=False)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read the files changed meanwhile again in a build of their own, after its own, never inside it"):
        expect([depth for depth, _ in self.builds.started]).to(equal([0, 0]))

    with it("should run no rules on them"):
        expect(self.builds.started[1][1].checks).to(equal(False))

    with it("should keep that build in a worker however few the files"):
        expect(self.builds.started[1][1].stays_apart).to(equal(True))


class BatchHoldingWrites:
    """A node batch on another thread, holding the Change Log's turn and the writes it has made so far
    (``FileTexts.held``), until let go."""

    def __init__(self, graph: Graph, path: Path, lines: list[str]) -> None:
        self._graph = graph
        self._path, self._lines = path, lines
        self._holding = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._held, daemon=True)
        self._thread.start()
        self._holding.wait(10)

    def _held(self) -> None:
        turns = self._graph.changes.taking_turns
        turns.acquire()
        writes = self._graph.file_texts.held()
        writes.__enter__()
        try:
            self._graph.file_texts.write(self._path, self._lines)
            self._holding.set()
            self._let_go.wait(10)
        finally:
            writes.__exit__(None, None, None)
            turns.release()

    def released(self) -> None:
        self._let_go.set()
        self._thread.join(10)


# Card b9cd2b3b9702 (Mockup, card 021408d03586): a check's refresh on another thread wrote the writes a batch on
# ux.json held so far, half its edits, and cleared them from the batch, which then answered "dictionary changed size
# during iteration" and lost links. A refresh writes the held writes only of a batch on its own thread.
with description("a graph's refresh while a node batch on another thread holds its writes") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refresh-beside-batch-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="refresh-beside-batch-checked-"))
        graph = shop(self.folder)
        counted(graph)
        self.file = self.folder / FIRST
        self.as_before = self.file.read_text(encoding="utf-8")
        batch = BatchHoldingWrites(graph, self.file, ["class First:\n", "    pass\n"])
        graph.reads.refreshed([WAITING[0]], self.checked / "beside.json")
        self.during_batch = self.file.read_text(encoding="utf-8")
        batch.released()
        self.after_batch = self.file.read_text(encoding="utf-8")

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with it("should leave the batch's file as it was while the batch holds its writes"):
        expect(self.during_batch).to(equal(self.as_before))

    with it("should leave the batch to write its file when it ends"):
        expect(self.after_batch).to(equal("class First:\n    pass\n"))


class CallComingToWait:
    """Whether a call waits for a graph's reads, as a catch-up's save that gives way asks it: one call comes to wait at
    the save's first look, and none after it; counting each save started (``Graph.save_json``)."""

    def __init__(self, graph: Graph) -> None:
        self.saves = 0
        self._asked = 0
        saves = graph.save_json

        def save_json(*args, **kwargs):
            self.saves += 1
            return saves(*args, **kwargs)

        graph.save_json = save_json

    def __call__(self) -> bool:
        """Whether a call waits now: only at the first look a save takes, the second time anyone asks, since the
        catch-up's turn before the save asks first."""
        self._asked += 1
        return self._asked == 2


# Card c62eddea46ce: a catch-up's save held the graph's reads 3 to 7 s, and a check arriving meanwhile waited it out.
with description("a graph's save once a restart's catch-up has read every file") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="saved-caught-up-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("changed by something no file read again accounts for, which only this process can save, with a call coming to wait for the graph's reads part way through the save"):
        with before.all:
            saved_shop(self.folder)
            graph = opened_again(self.folder)
            graph.reads.current(False, ["clean_engineering"])
            graph.build.changed()
            graph.reads.changed_unsaved()
            self.waiting = CallComingToWait(graph)
            reads = graph.reads
            with patch.object(type(reads), "must_give_way", new_callable=PropertyMock, side_effect=self.waiting):
                with reads.in_background():
                    reads.save_caught_up()
            self.graph = graph

        with it("should stop the save and save again once no call waits"):
            expect(self.waiting.saves).to(equal(2))

        with it("should leave no part of the save it stopped beside the saved graph"):
            expect([path.name for path in self.graph.saved_file.path.parent.iterdir() if path.name.endswith(".tmp")]).to(equal([]))

        with it("should hold the graph saved, with nothing left to save"):
            expect(self.graph.reads.saving.is_waiting).to(equal(False))


class ReadsHeld:
    """Another call holding a graph's reads on a thread of its own, as a put-off after-edit check does, until let go."""

    def __init__(self, graph: Graph) -> None:
        self._holding = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._held, args=(graph,), daemon=True)
        self._thread.start()
        self._holding.wait(10)

    def _held(self, graph: Graph) -> None:
        changing = graph.reads.changing
        with changing:
            self._holding.set()
            self._let_go.wait(10)

    def released(self) -> None:
        self._let_go.set()
        self._thread.join(10)


class DrawingAfterAnswer:
    """The thread that writes drawings after edits' answers, holding the change log's turn while it writes one, as
    *WritesAfterAnswer* does, its write waiting for the graph's reads."""

    def __init__(self, graph: Graph) -> None:
        self.written = threading.Event()
        self._thread = threading.Thread(target=self._drawn, args=(graph,), daemon=True)
        self._thread.start()

    def _drawn(self, graph: Graph) -> None:
        turns, reads = graph.changes.taking_turns, graph.reads
        with turns:
            with reads.unchanging_after_answer(["clean_engineering"]):
                self.written.set()

    def ended(self) -> None:
        self._thread.join(10)


def edit_took_turn(graph: Graph, seconds: float) -> bool:
    """Whether an edit on another thread took the change log's turn within seconds."""
    taken = threading.Event()

    def take() -> None:
        turns = graph.changes.taking_turns
        with turns:
            taken.set()

    threading.Thread(target=take, daemon=True).start()
    return taken.wait(seconds)


# Card 9eb5fa46b8a1: a 12-edit batch waited for the change log's turn while the thread writing drawings after edits'
# answers held it, itself waiting about 19 s for the graph's reads a put-off after-edit check held (server 14300).
with description("a drawing written after an edit's answer, holding the change log's turn, while another call holds the graph's reads") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="drawing-beside-check-"))
        graph = shop(self.folder)
        check = ReadsHeld(graph)
        self.drawing = DrawingAfterAnswer(graph)
        self.edit_took_turn = edit_took_turn(graph, 2)
        check.released()
        self.drawing.ended()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should let an edit take the change log's turn while it waits"):
        expect(self.edit_took_turn).to(equal(True))

    with it("should be written once the reads are let go"):
        expect(self.drawing.written.is_set()).to(equal(True))


# The cart with an operation a batch's edit added.
CART_PAID = "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def paid(self) -> int:\n        return 2\n"


def read_from(graph: Graph, path: str) -> list:
    """The nodes the graph's Clean Engineering holds read from the file at path."""
    in_graph = graph.practices.named("clean_engineering").reading.in_graph
    return [node for node in in_graph.nodes() if node.source_file is not None and Path(node.source_file).name == Path(path).name]


def ruled_operations(graph: Graph, path: str) -> set[str]:
    """The names of the operations read from the file at path whose node rules have run (*RulesNotRun*)."""
    owed = RulesNotRun(graph.practices.named("clean_engineering").reading.in_graph.root).nodes
    return {node.name for node in read_from(graph, path) if node.type == "Operation" and node.node_id not in owed}


def owed_operations(graph: Graph, path: str) -> set[str]:
    """The names of the operations read from the file at path whose node rules are not yet run (*RulesNotRun*)."""
    owed = RulesNotRun(graph.practices.named("clean_engineering").reading.in_graph.root).nodes
    return {node.name for node in read_from(graph, path) if node.type == "Operation" and node.node_id in owed}


@contextmanager
def a_step_a_build(given_way: Callable[[GraphReads], None] = lambda reads: None) -> Iterator[None]:
    """Each build of an after-edit check's rules stage takes one step, as when a call waits for the graph's reads before
    every step; given_way is told each time the check gives way, as the call it gave way to would act then."""
    with ExitStack() as stack:
        stack.enter_context(patch.object(GraphReads, "must_give_way", new_callable=PropertyMock, return_value=True))
        stack.enter_context(patch.object(GraphReads, "give_way", side_effect=given_way, autospec=True))
        yield


class RuleFailed(Exception):
    """A rule that fails as it runs, as one meeting a node it cannot read does."""


def scope_of_read(graph: Graph, kept: list) -> ExitStack:
    """Keep in kept the graph's scope each refresh build reads with; the builds carried out as the graph's own."""
    run = GraphBuild.run

    def kept_scope(build, task, state=None) -> None:
        if task.step is BuildStep.REFRESH:
            kept.append(build.graph.scope)
        run(build, task, state)

    stack = ExitStack()
    stack.enter_context(patch.object(GraphBuild, "run", side_effect=kept_scope, autospec=True))
    return stack


def happened_in_check(graph: Graph, happened: list[str]) -> ExitStack:
    """Note in happened each build of the rules stage ("rules") and each time the graph is marked changed and unsaved
    ("saved"), each carried out as the graph's own."""
    run, changed_unsaved = GraphBuild.run, GraphReads.changed_unsaved

    def noted_run(build, task, state=None) -> None:
        run(build, task, state)
        if task.step is BuildStep.RULES:
            happened.append("rules")

    def noted_save(reads) -> None:
        happened.append("saved")
        changed_unsaved(reads)

    stack = ExitStack()
    stack.enter_context(patch.object(GraphBuild, "run", side_effect=noted_run, autospec=True))
    stack.enter_context(patch.object(GraphReads, "changed_unsaved", side_effect=noted_save, autospec=True))
    return stack


def checked_after_held_write(graph: Graph, folder: Path, checked: Path) -> None:
    """Check FIRST after an edit, then, holding a batch's writes, write FIRST with an operation added and check it again,
    as a batch's after-edit check does on the thread holding the writes."""
    graph.reads.refreshed([FIRST], checked / "held-first.json", joins=True)
    texts = graph.file_texts
    with texts.held():
        texts.write(folder / FIRST, CART_PAID.splitlines(keepends=True))
        graph.reads.refreshed([FIRST], checked / "held-again.json", joins=True)


def failure_of_check_with_rule_failing(graph: Graph, checked: Path, scopes: list) -> Exception | None:
    """Check FIRST after an edit, a step a build, while Clean Engineering's node rules fail as they run, after the
    supplements' steps ran; keep in scopes the scope each refresh build read with; answer the failure the check passed on."""
    with a_step_a_build(), scope_of_read(graph, scopes), patch.object(PracticeRuleRun, "_check_each_node", side_effect=RuleFailed(), autospec=True):
        try:
            graph.reads.refreshed([FIRST], checked, joins=True)
        except RuleFailed as failure:
            return failure
    return None


def happened_with_folder_closed_between_steps(graph: Graph, checked: Path) -> list[str]:
    """Check FIRST after an edit, a step a build, while the call the check gives way to after its first step of rules
    opens no folder; what happened, in order (``happened_in_check``)."""
    happened: list[str] = []
    given: list[int] = []

    def given_way(reads: GraphReads) -> None:
        given.append(1)
        # Once the check has read its file and run a step of its rules, a call opens no folder.
        if len(given) == 3:
            graph.scope = LoadScope(None)

    with a_step_a_build(given_way), happened_in_check(graph, happened):
        graph.reads.refreshed([FIRST], checked, joins=True)
    return happened


# A bookshop every practice reads, whose till calls the cart's add, and whose cart has a spec, a story and an aggregate.
DEPENDED_SHOP = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book To Cart\n",
    ".context/bounded-context-map.md": "# Bookshop\n\n## Ordering\n\nTakes orders.\n\n### Cart\n\nKeeps what a shopper buys.\n",
    "story_tests/sell-books/fill-cart/add_book_to_cart_story.test.md": (
        "# Add Book To Cart\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n"
    ),
    SHOP_CARD: "# Shop\n\n## Purpose\n\nSells books.\n",
    FIRST: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "shop/till.py": "from shop.cart import Cart\n\n\nclass Till:\n    def ring(self, cart: Cart) -> None:\n        cart.add(\"book\")\n",
    "shop/cart_spec.py": "from mamba import description, it\n\nwith description('a cart'):\n    with it('holds one book'):\n        pass\n",
}
# The cart's add taking more than its till passes, which a rule of its parameters finds and its till's call reaches.
CART_TAKING_MORE = "class Cart:\n    def add(self, title: str, copies: int, gift: bool, note: str, wrap: bool, sender: str) -> None:\n        self.title = title\n"
# The cart with a second operation added to CART_PAID by a later edit.
CART_EMPTIED = CART_PAID + "\n    def emptied(self) -> None:\n        self.title = \"\"\n"


def bookshop(folder: Path) -> Graph:
    """A graph of every practice read whole from DEPENDED_SHOP written in folder."""
    for path, text in DEPENDED_SHOP.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8")
    graph = Graph(PRACTICE_CATALOGUE.create_all())
    graph.reads.open(folder)
    graph.scope = LoadScope(folder)
    graph.reads.load(True, False)
    return graph


def checked_stepped_and_whole(folder: Path, checked: Path) -> tuple[Graph, Graph]:
    """Two bookshops whose cart's add was changed to CART_TAKING_MORE, each checked after the edit: the first by the
    stepped check, a step a build, the second by the same check run in one build, as a refresh no edit joins runs it."""
    stepped, whole = bookshop(folder / "stepped" / "shop"), bookshop(folder / "whole" / "shop")
    for graph, name in ((stepped, "stepped"), (whole, "whole")):
        (folder / name / "shop" / FIRST).write_text(CART_TAKING_MORE, encoding="utf-8")
    with a_step_a_build():
        stepped.reads.refreshed([FIRST], checked / "dependants-stepped.json", joins=True)
    whole.reads.refreshed([FIRST], checked / "dependants-whole.json")
    return stepped, whole


def findings_of(graph: Graph) -> list[tuple[str, str, str, str]]:
    """Every violation on every practice's nodes, as the practice, the node, the rule and the message, sorted."""
    found = []
    for practice in graph.practices.opened.values():
        for node in practice.reading.in_graph.nodes():
            found.extend((practice.key, node.node_id, violation.rule, violation.message) for violation in node.rules.violations)
    return sorted(found)


def not_yet_run_of(graph: Graph) -> dict[str, tuple[list[str], list[str]]]:
    """Each practice's checks over the whole practice and nodes whose rules are not yet run (*RulesNotRun*), sorted."""
    held = {}
    for practice in graph.practices.opened.values():
        not_run = RulesNotRun(practice.reading.in_graph.root)
        held[practice.key] = (sorted(not_run.checks), sorted(not_run.nodes))
    return held


def checked_with_second_edit_between_steps(graph: Graph, folder: Path, checked: Path) -> None:
    """Check FIRST after an edit writes CART_PAID, a step a build, while the call the check gives way to after its first
    step of rules is a second edit of FIRST, writing CART_EMPTIED and reading it with no rule run, as an edit reads its
    file; then the second edit's own check."""
    (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
    given: list[int] = []

    def second_edit() -> None:
        (folder / FIRST).write_text(CART_EMPTIED, encoding="utf-8")
        graph.reads.refresh([str(folder / FIRST)], apart=False, checks=False)

    def given_way(reads: GraphReads) -> None:
        given.append(1)
        if len(given) != 3:
            return
        edit = threading.Thread(target=second_edit)
        changing = reads.changing
        with changing.let_go():
            edit.start()
            edit.join(30)

    with a_step_a_build(given_way):
        graph.reads.refreshed([FIRST], checked / "second-edit-first.json", joins=True)
    graph.reads.refreshed([FIRST], checked / "second-edit-again.json", joins=True)


# The review of 003d555dc (card 628b5964ad27): the check stepping its rules tested whether its files were held checked
# before a batch's held writes were written, gave up without keeping what its steps ran when its files left the graph's
# folder, and marked the graph stale, and every rule of a failed step run, when one rule failed.
with description("a graph's after-edit check, which reads its file and then runs its rules a step at a time") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="stepped-check-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="stepped-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that reads a change whose node has dependants, beside the same check in one build"):
        with before.all:
            self.stepped, self.whole = checked_stepped_and_whole(self.folder / "dependants", self.checked)

        with it("should find what the check in one build finds"):
            expect(findings_of(self.stepped)).to(equal(findings_of(self.whole)))

        with it("should leave the same rules not yet run as the check in one build"):
            expect(not_yet_run_of(self.stepped)).to(equal(not_yet_run_of(self.whole)))

    with context("with a second edit of the same file made between its steps"):
        with before.all:
            folder = self.folder / "second-edit"
            self.graph = graph = shop(folder)
            checked_with_second_edit_between_steps(graph, folder, self.checked)

        with it("should read the second edit into the graph"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("emptied"))

        with it("should run the rules of the second edit's nodes"):
            expect(ruled_operations(self.graph, FIRST)).to(contain("emptied"))

    with context("that checks a file a batch's held write changed, after a check of the same file"):
        with before.all:
            folder = self.folder / "held"
            self.graph = graph = shop(folder)
            checked_after_held_write(graph, folder, self.checked)

        with it("should read the held write into the graph"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("paid"))

        with it("should run the rules of the nodes read from the file"):
            expect(ruled_operations(self.graph, FIRST)).to(contain("paid"))

    with context("whose rules fail in a step after the steps before it ran"):
        with before.all:
            folder = self.folder / "failing"
            self.graph = graph = shop(folder)
            (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.scopes: list = []
            self.failure = failure_of_check_with_rule_failing(graph, self.checked / "failing.json", self.scopes)

        with it("should pass the failure on to the check"):
            expect(self.failure).to(be_a(RuleFailed))

        with it("should hold the file as read"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("paid"))

        with it("should leave the graph not stale"):
            expect(self.graph.reads.stale_because).to(be_none)

        with it("should keep the rules of the failed step owed"):
            expect(owed_operations(self.graph, FIRST)).to(contain("paid"))

        with it("should put the graph's scope back as the read left it"):
            expect(self.graph.scope).to(be(self.scopes[-1]))

    with context("whose files a call given way to between its steps takes out of the graph's folder"):
        with before.all:
            folder = self.folder / "taken-out"
            graph = shop(folder)
            (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.happened = happened_with_folder_closed_between_steps(graph, self.checked / "taken-out.json")

        with it("should save what the steps before it ran"):
            expect(self.happened[self.happened.index("rules"):]).to(contain("saved"))


def ruled_after_read(folder: Path, since: int, finished: bool) -> tuple[RefreshedFiles, list[Path]]:
    """The files a refresh read with no rule run, the graph then at revision 4, and a step of the rules stage that took
    the graph from revision since to since + 1, finishing the stage when finished; with the files read."""
    file = folder / "cart.py"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("class Cart:\n    pass\n", encoding="utf-8")
    refreshed = RefreshedFiles()
    refreshed.keep(RefreshedFiles.states_of([file]), 4, checked=False)
    refreshed.ruled(since, since + 1, finished)
    return refreshed, [file]


# The review of 003d555dc (card 1e84700583e6): a check's rules stage holds its files checked only once it finished, with
# nothing else changing the graph between its read and its steps.
with description("the files a graph's last refresh read, as the steps of an after-edit check's rules stage rule them") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="ruled-files-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a stage that finished, nothing changing the graph between"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "finished", 4, True)

        with it("should hold the files checked"):
            expect(self.refreshed.hold(self.files, 5)).to(equal(True))

    with context("with a step that left steps to take"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "steps-left", 4, False)

        with it("should hold the files read"):
            expect(self.refreshed.hold(self.files, 5, checks=False)).to(equal(True))

        with it("should not hold the files checked"):
            expect(self.refreshed.hold(self.files, 5)).to(equal(False))

    with context("with the graph changed between the read and the step"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "changed-between", 5, True)

        with it("should not hold the files"):
            expect(self.refreshed.hold(self.files, 6, checks=False)).to(equal(False))


class KeptWorkerAnswering:
    """The graph's kept worker carrying out each order at once, answering the graph as the server holds it."""
    is_alive = True
    generation = 0

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def run(self, files: list[str]) -> int:
        Path(files[1]).write_text(SavedGraph.from_graph(self._graph).text, encoding="utf-8")
        return 0

