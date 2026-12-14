"""The graph worker's import of the modules a build order names (#136): an overlay of the project's own guidelines is
imported under the name the cdd server gave it when it started, so an overlay renamed or removed since then is not
found, and the worker says so and what fixes it, instead of failing on a bare missing module."""

import contextlib
import errno
import gc
import io
import json
import shutil
import sys
import time
import weakref
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall

from harness.graph.graph import Graph
from harness.graph.graph_build import ANSWER_GONE_EXIT, NO_SPACE_EXIT, BuildOrder, BuildStep, BuildTask
from harness.graph import graph_worker
from harness.graph.graph_worker import COLLECTIONS_BETWEEN_WHOLE, FROZEN_GROWTH_BEFORE_WHOLE, KEPT_WORKER_DONE, CollectedBetweenOrders, KeptGraph, ProjectOverlayGone, _serve_kept, import_registering_module
from harness.graph.graph_file_written import GraphFileWritten
from harness.graph.load_scope import LoadScope
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.edge import Edge, EdgeType
from harness.graph.saved_graph import GRAPH_FILE_NAME, GraphChanges, SavedGraph, SavedNode, SavedPractice, file_stamp
from harness.graph.settled_heap import SETTLED_HEAP
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.project_guidelines import PACKAGE_PREFIX
import cdd_guidance.practices  # noqa: F401 - registers the practices a kept worker makes a graph of its own of
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ThrowawayProject
from cdd_guidance.practices.stories.model.story_map import StoryMap

GONE_OVERLAY = f"{PACKAGE_PREFIX}74bbc24bd904.pml_lern_domain_driven"


with description("a build order's module that the graph worker imports"):
    with context("that is a project overlay renamed or removed since the cdd server started"):
        with it("should say the overlay was renamed or removed and that the cdd server needs a restart"):
            expect(lambda: import_registering_module(GONE_OVERLAY)).to(raise_error(ProjectOverlayGone, contain("pml_lern_domain_driven was renamed or removed", "restart the cdd server")))

    with context("that is a module of CDD's own that is missing"):
        with it("should fail as the import does, naming the module"):
            expect(lambda: import_registering_module("harness.graph.no_such_module")).to(raise_error(ModuleNotFoundError, contain("no_such_module")))


def _kept_worker_files_in_a_removed_folder(build_folder_gone: bool) -> tuple[bool, bool]:
    """Have a kept worker carry out an order whose answers folder, and its build folder when build_folder_gone, were
    removed since the server named its answer file and changes file, as a temp folder clean-up removes them; whether
    each was written."""
    folder = Path(SPEC_FOLDERS.made())
    graph = Graph([])
    order = folder / "order.json"
    state = folder / "answer-0.json"
    state.write_text(SavedGraph.from_graph(graph).text, encoding="utf-8")
    order.write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH, checks=False), state).text, encoding="utf-8")
    answer, changes = folder / "answers" / "answer-1.json", folder / ("build" if build_folder_gone else "") / "changes.json"
    KeptGraph().carry_out(str(order), str(answer), str(changes))
    written = answer.is_file(), changes.is_file()
    shutil.rmtree(folder, ignore_errors=True)
    return written


# Card 1e2693a5c20b: validate failed with GraphBuildFailed when the graph's answers folder was gone.
with description("a kept graph worker whose answers folder is gone"):
    with it("should make the folder again and write its answer"):
        expect(_kept_worker_files_in_a_removed_folder(build_folder_gone=False)[0]).to(equal(True))

    # Card dfe7152b635a: the changes file sits in the build's own temp folder, which a clean-up may remove as well.
    with context("and whose build folder is gone too"):
        with it("should make that folder again and write what its build changed"):
            expect(_kept_worker_files_in_a_removed_folder(build_folder_gone=True)[1]).to(equal(True))


def _kept_worker_failing(errors_at: str, folder_in_its_place: bool = False) -> tuple[str, bool]:
    """Have a kept worker serve one order that fails, whose errors file is errors_at in a new folder, with a folder in
    its place when folder_in_its_place, as a write refused for any reason but a missing folder; what the worker printed
    and whether the errors were written."""
    folder = Path(SPEC_FOLDERS.made())
    errors = folder / errors_at
    if folder_in_its_place:
        errors.mkdir(parents=True)
    order = json.dumps([str(folder / "no-order.json"), str(folder / "answer-1.json"), str(folder / "changes.json"), str(errors), str(folder / "saved.json")])
    printed, stdin = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(order + "\n")
    try:
        with contextlib.redirect_stdout(printed):
            _serve_kept()
    finally:
        sys.stdin = stdin
    written = errors.is_file()
    shutil.rmtree(folder, ignore_errors=True)
    return printed.getvalue(), written


with description("a kept graph worker whose order fails after its build folder is gone"):
    with it("should make the folder again and write the failure"):
        expect(_kept_worker_failing("build/errors.txt")[1]).to(equal(True))

    with it("should still say it is done with the order, so the server does not wait on it"):
        expect(_kept_worker_failing("build/errors.txt")[0]).to(contain(f"{KEPT_WORKER_DONE}1"))


# Card 4db3b4efe744: a write of the errors file that fails for any reason, such as permissions, ended the kept worker
# before it said it was done, and the server waited on it for good.
with description("a kept graph worker whose order fails and whose errors file cannot be written"):
    with it("should still say it is done with the order, so the server does not wait on it"):
        expect(_kept_worker_failing("errors.txt", folder_in_its_place=True)[0]).to(contain(f"{KEPT_WORKER_DONE}1"))

    with it("should report that it could not write the failure, and the failure itself"):
        expect(_kept_worker_failing("errors.txt", folder_in_its_place=True)[0]).to(contain("could not write the order's failure", "no-order.json"))


def _kept_worker_refused_space() -> str:
    """Have a kept worker serve one order whose answer the disk refuses to write for lack of space; what it printed."""

    def refused(_kept, _order_file, result, _changes_file) -> None:
        raise OSError(errno.ENOSPC, "No space left on device", result)

    folder = Path(SPEC_FOLDERS.made())
    carry_out, stdin = KeptGraph.carry_out, sys.stdin
    KeptGraph.carry_out = refused
    sys.stdin = io.StringIO(json.dumps([str(folder / "order.json"), str(folder / "answer-1.json"), str(folder / "changes.json"), str(folder / "errors.txt"), str(folder / "saved.json")]) + "\n")
    printed = io.StringIO()
    try:
        with contextlib.redirect_stdout(printed):
            _serve_kept()
    finally:
        KeptGraph.carry_out, sys.stdin = carry_out, stdin
        gc.enable()
        shutil.rmtree(folder, ignore_errors=True)
    return printed.getvalue()


# Card 7e9689727958: a worker that ran out of space writing its answer said it was done with 1, as any failure, so the
# server marked the graph stale and its reads in the background stopped.
with description("a kept graph worker whose order the disk refuses for lack of space"):
    with it("should say it is done with the order with the exit for no space, so the server waits for space and tries again"):
        expect(_kept_worker_refused_space()).to(contain(f"{KEPT_WORKER_DONE}{NO_SPACE_EXIT}"))


def _kept_worker_serving_an_order_whose_answer_is_gone() -> str:
    """Have a kept worker serve an order that starts from an answer whose folder was removed after the server named it,
    as a temp folder clean-up removes it; what the worker printed."""
    folder = Path(SPEC_FOLDERS.made())
    graph = Graph([])
    state = folder / "answers" / "answer-11.json"
    order = folder / "order.json"
    order.write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH, checks=False), state).text, encoding="utf-8")
    line = json.dumps([str(order), str(folder / "answer-12.json"), str(folder / "changes.json"), str(folder / "errors.txt"), str(folder / "saved.json")])
    printed, stdin = io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(line + "\n")
    try:
        with contextlib.redirect_stdout(printed):
            _serve_kept()
    finally:
        sys.stdin = stdin
        shutil.rmtree(folder, ignore_errors=True)
    return printed.getvalue()


# GitHub #192: validate failed with GraphBuildFailed, the worker's FileNotFoundError reading answer-11.json, an answer
# the order started from whose folder had been removed while the cdd server kept running.
with description("a kept graph worker given an order whose answer is gone"):
    with it("should say the answer is gone, so the server sends the order again with its graph written in"):
        expect(_kept_worker_serving_an_order_whose_answer_is_gone()).to(contain(f"{KEPT_WORKER_DONE}{ANSWER_GONE_EXIT}"))


def _kept_worker_watched_collecting() -> tuple[list[str], bool]:
    """Have a kept worker serve one order, its build watched; what happened in order: whether garbage collection was on
    as the build ran ("collection on in the build" or "collection off in the build"), each line it printed, and each
    collection it ran; and whether collection is on once the worker stops."""
    happened: list[str] = []

    class _Printed(io.StringIO):
        def write(self, text: str) -> int:
            if text.rstrip("\n"):
                happened.append(f"printed {text.rstrip(chr(10))}")
            return len(text)

    def watched_build(_kept, _order_file, _result, _changes_file) -> None:
        happened.append(f"collection {'on' if gc.isenabled() else 'off'} in the build")

    def watched_collect(*_arguments) -> int:
        happened.append("collected")
        return 0

    carry_out, collect, stdin = KeptGraph.carry_out, gc.collect, sys.stdin
    KeptGraph.carry_out, gc.collect = watched_build, watched_collect
    sys.stdin = io.StringIO(json.dumps(["order.json", "answer-1.json", "changes.json", "errors.txt", "saved.json"]) + "\n")
    try:
        with contextlib.redirect_stdout(_Printed()):
            _serve_kept()
        on_after = gc.isenabled()
    finally:
        KeptGraph.carry_out, gc.collect, sys.stdin = carry_out, collect, stdin
        gc.enable()
    return happened, on_after


# Card 60058fc5eccd: py-spy on the kept worker checking one file found garbage collection taking half of the save and the
# comparison of a large graph, each pass over the hundreds of thousands of objects the graph holds.
with description("a kept graph worker serving an order"):
    with it("should collect no garbage while it carries the order out"):
        expect(_kept_worker_watched_collecting()[0][0]).to(equal("collection off in the build"))

    with it("should collect the order's garbage once it has said it is done, while the server reads the answer"):
        expect(_kept_worker_watched_collecting()[0][1:]).to(equal([f"printed {KEPT_WORKER_DONE}0", "collected"]))

    with it("should turn collection on again once it stops serving orders"):
        expect(_kept_worker_watched_collecting()[1]).to(equal(True))


class _OrdersThenQuiet:
    """A kept worker's stdin: orders lines, one behind another, then quiet for quiet_seconds before closing, as a
    catch-up's batches arrive and then a pause with no call."""

    def __init__(self, orders: int, quiet_seconds: float = 0.0) -> None:
        self._lines = [json.dumps([f"order-{number}.json", f"answer-{number}.json", "changes.json", "errors.txt", "saved.json"]) + "\n" for number in range(orders)]
        self._quiet_seconds = quiet_seconds

    def __iter__(self):
        yield from self._lines
        time.sleep(self._quiet_seconds)


def _whole_walks_serving(orders: _OrdersThenQuiet) -> list[str]:
    """Have a kept worker serve the orders of its stdin, each on the graph it held, its builds and collections watched; each
    order it carried out ("order") and each collection that walked everything it kept ("walked everything"), in order.
    The collector is watched, not run, so the example walks nothing itself."""
    happened: list[str] = []

    def watched_build(kept, _order_file, _result, _changes_file) -> None:
        kept.kept_its_graph = True
        happened.append("order")

    def watched_unfreeze() -> None:
        happened.append("walked everything")

    carry_out, collect, freeze, unfreeze, stdin = KeptGraph.carry_out, gc.collect, gc.freeze, gc.unfreeze, sys.stdin
    idle = getattr(graph_worker, "IDLE_SECONDS_BEFORE_WHOLE", None)
    KeptGraph.carry_out, gc.collect, gc.freeze, gc.unfreeze, sys.stdin = watched_build, lambda *_arguments: 0, lambda: None, watched_unfreeze, orders
    graph_worker.IDLE_SECONDS_BEFORE_WHOLE = 0.01
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _serve_kept()
    finally:
        KeptGraph.carry_out, gc.collect, gc.freeze, gc.unfreeze, sys.stdin = carry_out, collect, freeze, unfreeze, stdin
        graph_worker.IDLE_SECONDS_BEFORE_WHOLE = idle
        gc.enable()
    # The worker gives its frozen objects back to the collector as it stops serving, which is no walk between orders.
    return happened[:-1] if happened[-1:] == ["walked everything"] else happened


# Card 07bd591e640d: a catch-up's batches came one behind another, and after every 21st the kept worker walked the 2.9
# million objects it keeps, 1.1 s that the next batch, or a check arriving behind it, waited out every 5 to 7 s.
with description("a kept graph worker due to walk everything it keeps"):
    with context("with orders one behind another"):
        with it("should carry out each order without walking everything it keeps"):
            expect(_whole_walks_serving(_OrdersThenQuiet(COLLECTIONS_BETWEEN_WHOLE + 3))).to(equal(["order"] * (COLLECTIONS_BETWEEN_WHOLE + 3)))

    with context("that waits a moment with no order"):
        with it("should walk everything it keeps while it waits"):
            expect(_whole_walks_serving(_OrdersThenQuiet(COLLECTIONS_BETWEEN_WHOLE, quiet_seconds=0.05))).to(equal(["order"] * COLLECTIONS_BETWEEN_WHOLE + ["walked everything"]))


class _Cycle:
    """An object that refers to itself, so only the garbage collector frees it."""

    def __init__(self) -> None:
        self.itself = self


def _cycle_freed_after_an_order_on_the_held_graph() -> bool:
    """Whether garbage made of an object that refers to itself, kept by the worker until an order on the graph it held
    is answered and let go of after it, is freed by the collection after the next such order. The heap is settled
    first without walking it, so each collection walks only what the example made."""
    SETTLED_HEAP.settle_held()
    collection = CollectedBetweenOrders().__enter__()
    cycle = _Cycle()
    watched = weakref.ref(cycle)
    try:
        collection.collect(kept_graph=True)
        del cycle
        collection.collect(kept_graph=True)
        return watched() is None
    finally:
        collection.__exit__(None, None, None)


def _frozen_after_collecting() -> int:
    """How many more objects than before the collection after an order on the held graph leaves out of the collections
    after it, the heap settled first without walking it."""
    SETTLED_HEAP.settle_held()
    before = gc.get_freeze_count()
    collection = CollectedBetweenOrders().__enter__()
    try:
        collection.collect(kept_graph=True)
        return gc.get_freeze_count() - before
    finally:
        collection.__exit__(None, None, None)


# Card 0691998bc64e: the collection after each one-file check walked every object of the graph the worker keeps, about
# six million on this repository's graph, 2.5 s that the next check waited behind; the garbage of a check is a small part.
# A collection that walks everything, after an order that made a graph of its own or after as many orders on the held
# graph as it collects between walking it all, walks every object of the process: graph_worker_collections_heavy_spec.
class _CollectorKeeping:
    """Python's collector as a kept worker uses it, each collection leaving survivors young objects for the worker to
    freeze, and counting the walks of everything it keeps; it walks nothing itself."""

    def __init__(self, survivors: int) -> None:
        self._survivors = survivors
        self.walks = 0

    def isenabled(self) -> bool:
        return True

    def disable(self) -> None:
        pass

    def enable(self) -> None:
        pass

    def collect(self, *_generation: int) -> int:
        return 0

    def get_objects(self, generation: int | None = None) -> list[None]:
        return [None] * self._survivors if generation == 2 else []

    def freeze(self) -> None:
        pass

    def unfreeze(self) -> None:
        self.walks += 1


def _whole_due_after_an_order_freezing(survivors: int, walked_after: bool = False) -> bool:
    """Whether a walk of everything a kept worker keeps is due after one order on the graph it held whose collection left
    survivors objects to freeze, and, when walked_after, a walk of everything after it."""
    collection = CollectedBetweenOrders(_CollectorKeeping(survivors))
    collection.collect(kept_graph=True)
    if walked_after:
        collection.collect_whole()
    return collection.whole_due


# Card d2e570a6f3d4: a check of one code file on a copy of this repository's graph froze about 600,000 objects, 40 to 55
# MB, much of it garbage, and twenty orders between walks of everything held about a gigabyte of it frozen.
with description("a kept graph worker whose orders froze many objects since it walked everything it keeps"):
    with context("as many as it may freeze before a walk"):
        with it("should be due to walk everything it keeps"):
            expect(_whole_due_after_an_order_freezing(FROZEN_GROWTH_BEFORE_WHOLE)).to(equal(True))

    with context("fewer than that"):
        with it("should not be due to walk everything it keeps"):
            expect(_whole_due_after_an_order_freezing(FROZEN_GROWTH_BEFORE_WHOLE - 1)).to(equal(False))

    with context("that then walked everything"):
        with it("should not be due to walk everything again"):
            expect(_whole_due_after_an_order_freezing(FROZEN_GROWTH_BEFORE_WHOLE, walked_after=True)).to(equal(False))


with description("the garbage a kept graph worker collects between orders"):
    with context("after an order carried out on the graph it held"):
        with it("should leave what it kept out of the collections after it"):
            expect(_frozen_after_collecting() > 0).to(equal(True))

        with it("should leave garbage among what it kept until a collection walks it all"):
            expect(_cycle_freed_after_an_order_on_the_held_graph()).to(equal(False))


def _kept_worker_given_the_whole_graph_after_its_answer(step: BuildStep, held: list[str] | None = None, from_saved_file: bool = False) -> tuple[bool, bool]:
    """Have a kept worker answer a refresh of a graph that holds no practice, then carry out an order of step that holds
    the whole graph again, as the server sends one once a change no file read again accounts for changed its graph, of
    the practices held names when given, or that names the graph's saved file when from_saved_file, as the server's
    order names it once the graph was saved; whether that order's whole answer and what it changed were written."""
    folder = Path(SPEC_FOLDERS.made())
    graph, kept = Graph([]), KeptGraph()
    saved = folder / "graph.json"
    saved.write_text(SavedGraph.from_graph(graph).text, encoding="utf-8")
    try:
        for count, task in enumerate([BuildTask(BuildStep.REFRESH, checks=False), BuildTask(step, checks=False)], start=1):
            before = (saved, file_stamp(saved)) if count == 2 and from_saved_file else (SavedGraph.from_graph(graph), None)
            document = json.loads(BuildOrder.from_graph(graph, task, *before).text)
            if count == 2 and held is not None:
                document["held"] = held
            (folder / f"order-{count}.json").write_text(json.dumps(document), encoding="utf-8")
            kept.carry_out(str(folder / f"order-{count}.json"), str(folder / f"answer-{count}.json"), str(folder / f"changes-{count}.json"))
        return (folder / "answer-2.json").is_file(), (folder / "changes-2.json").is_file()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# Issue #197: a refresh whose order held the whole graph, sent after a story map write changed the server's graph in a way
# no file read again accounts for, made a graph of its own in the kept worker, with every cache cold: on a large
# repository the TDD overlay walked every test file's calls again for most of a minute.
with description("a kept graph worker given the whole graph again after its last answer"):
    with before.all:
        # The practices a worker makes a graph of its own of read their guidance once a process, 50 ms the first time.
        PRACTICE_CATALOGUE.create_all(fidelity=None)

    with context("for a refresh, of the practices the graph it holds is of"):
        with it("should carry it out on the graph it holds, writing only what the refresh changed"):
            expect(_kept_worker_given_the_whole_graph_after_its_answer(BuildStep.REFRESH)).to(equal((False, True)))

    with context("for a refresh, of other practices than the graph it holds is of"):
        with it("should carry it out on a graph of its own, writing its whole answer"):
            expect(_kept_worker_given_the_whole_graph_after_its_answer(BuildStep.REFRESH, held=["stories"])[0]).to(equal(True))

    # Card 2f5349326f11: the order names the graph's saved file instead of holding the graph written in.
    with context("for a refresh that starts from the graph's saved file"):
        with it("should carry it out on the graph it holds, writing only what the refresh changed"):
            expect(_kept_worker_given_the_whole_graph_after_its_answer(BuildStep.REFRESH, from_saved_file=True)).to(equal((False, True)))

    with context("for a read"):
        with it("should carry it out on a graph of its own, writing its whole answer"):
            expect(_kept_worker_given_the_whole_graph_after_its_answer(BuildStep.READ)[0]).to(equal(True))


def _first_order_holding_the_whole_graph(step: BuildStep) -> tuple[bool, bool]:
    """Have a kept worker that holds no graph yet carry out an order of step holding the whole graph, as the server sends
    the first refresh after it opened its saved graph; whether the order's whole answer and what it changed were
    written."""
    folder = Path(SPEC_FOLDERS.made())
    graph, kept = Graph([]), KeptGraph()
    try:
        (folder / "order.json").write_text(BuildOrder.from_graph(graph, BuildTask(step, checks=False), SavedGraph.from_graph(graph)).text, encoding="utf-8")
        kept.carry_out(str(folder / "order.json"), str(folder / "answer.json"), str(folder / "changes.json"))
        return (folder / "answer.json").is_file(), (folder / "changes.json").is_file()
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# Card b9cd2b3b9702: the first refresh after the server opened its saved graph holds the whole graph, and a worker that
# held none answered only the whole graph, which the server read back (128 MB on this repository, about 8 s), the most
# of a first node edit's 54 s.
with description("a kept graph worker's first order, holding the whole graph"):
    with context("for a refresh"):
        with it("should write what the refresh changed beside its whole answer, so the server takes only the changes"):
            expect(_first_order_holding_the_whole_graph(BuildStep.REFRESH)).to(equal((True, True)))

    with context("for a read"):
        with it("should write its whole answer alone"):
            expect(_first_order_holding_the_whole_graph(BuildStep.READ)).to(equal((True, False)))


def _kept_worker_note_of_its_order(saves: bool) -> tuple[GraphFileWritten | None, tuple[int, int] | None]:
    """Have a kept worker carry out a read of a folder's graph that saves it when saves says, then note its save; what
    the note says and the saved file's time and size."""
    folder = Path(SPEC_FOLDERS.made())
    graph, kept = Graph([]), KeptGraph()
    graph.scope, graph.kept_in = LoadScope(folder), folder
    try:
        (folder / "order.json").write_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.READ, saves=saves, checks=False), SavedGraph.from_graph(graph)).text, encoding="utf-8")
        kept.carry_out(str(folder / "order.json"), str(folder / "answer.json"), str(folder / "changes.json"))
        kept.save_noted_at(str(folder / "saved.json"))
        return GraphFileWritten.from_note(folder / "saved.json"), file_stamp(folder / GRAPH_FILE_NAME)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


# Card cfed10d7d049: a worker that saved the graph said nothing of it, so the cdd server wrote the whole graph again in
# its own interpreter before the file was next read, holding other chats' calls.
with description("a kept graph worker's order that saves the graph"):
    with it("should note the saved file's time and size as its save left them, for the server to count the save"):
        written, stamp = _kept_worker_note_of_its_order(saves=True)
        expect(written.stamp).to(equal(stamp))

    with context("that does not save it"):
        with it("should note no save"):
            expect(_kept_worker_note_of_its_order(saves=False)[0]).to(equal(None))


_SHOP = "src/answered_shop.py"
_CART, _TOTAL, _COUNT = (f"clean_engineering:{kind}:{_SHOP}:{name}" for kind, name in [("OoadClass", "Cart"), ("Operation", "total:Cart"), ("Operation", "count:Cart")])


class _RestoredThenRefreshed:
    """A kept worker that restored a graph's saved file holding a class that owns two operations, as its first order,
    then refreshed the class's file twice, the file unchanged the second time; what it holds and answered."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made())
        shop = self.folder / _SHOP
        shop.parent.mkdir(parents=True)
        shop.write_text("class Cart:\n    def total(self) -> int:\n        return 0\n\n    def count(self) -> int:\n        return 1\n", encoding="utf-8")
        self.kept = KeptGraph()
        self._graph = Graph()
        self._graph.practices.choose({self._graph.practices.held["clean_engineering"]: self.folder})
        restored = self._restored()
        self.refreshed(shop, "restored.json", "refreshed")
        gc.collect()
        self.restored_alive = sorted(node.name for node in (ref() for ref in restored) if node is not None)
        self.answer_copies = self._answer_copies()
        self.second = self.refreshed(shop, "refreshed.json", "refreshed-again")

    def _restored(self) -> list[weakref.ref]:
        """Write the saved file, have the worker restore it, and answer a weak reference to each node it restored."""
        saved = self.folder / GRAPH_FILE_NAME
        nodes = [SavedNode({"node_id": node_id, "name": node_id.split(":")[3], "type": kind, "practice": "clean_engineering", "file": _SHOP, "line": 1, "end_line": 6, "stage": "", "facts": {}}) for node_id, kind in [(_CART, "OoadClass"), (_TOTAL, "Operation"), (_COUNT, "Operation")]]
        owns = EdgeType("owns", 2, "direct")
        SavedGraph([], {"clean_engineering": SavedPractice.from_fields("clean_engineering", str(self.folder), {}, nodes, [Edge(owns, _CART, _TOTAL), Edge(owns, _CART, _COUNT)], [])}).written_at(saved)
        self._graph.scope = LoadScope(self.folder).refreshing([])
        (self.folder / "restore.json").write_text(BuildOrder.from_graph(self._graph, BuildTask(BuildStep.REFRESH, checks=False), saved, file_stamp(saved)).text, encoding="utf-8")
        self.kept.carry_out(str(self.folder / "restore.json"), str(self.folder / "restored.json"), str(self.folder / "restored-changes.json"))
        return [weakref.ref(node) for node in self.kept._graph.practices.opened["clean_engineering"].reading.in_graph.nodes()]

    def refreshed(self, shop: Path, answer: str, name: str) -> GraphChanges:
        """Have the worker refresh shop from its last answer, at answer; what it answered changed."""
        self._graph.scope = LoadScope(self.folder).refreshing([str(shop)])
        (self.folder / f"{name}-order.json").write_text(BuildOrder.from_graph(self._graph, BuildTask(BuildStep.REFRESH, checks=False), self.folder / answer).text, encoding="utf-8")
        self.kept.carry_out(str(self.folder / f"{name}-order.json"), str(self.folder / f"{name}.json"), str(self.folder / f"{name}-changes.json"))
        return GraphChanges.from_text((self.folder / f"{name}-changes.json").read_text(encoding="utf-8"))

    def _answer_copies(self) -> list[str]:
        """Each node record and each edge by its ends' ids alive for the class's file: a second copy of what the graph
        holds, which no save or answer is being written from now."""
        alive = gc.get_objects()
        records = [f"node {held.node_id}" for held in alive if type(held) is SavedNode and held.file == _SHOP]
        edges = [f"edge {held.parent} -> {held.child}" for held in alive if type(held) is Edge and held.parent == _CART]
        return records + edges

    def removed(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)


# Card d8e1a081e014: the refresh's reach kept every node held before it, and the places of the nodes it let go of were kept
# by them, until the next refresh; a refresh of 360 files kept 26,000 nodes and 380,000 edges, about 270 MB, alive.
# Card bf5aab794c17: the worker's last answer (*AnsweredGraph*) kept a second copy of every node's record and every edge,
# about 186 MB of main's graph, so a refresh answered only what changed.
with description("a kept graph worker that refreshed a file of the graph it restored from the saved file"):
    with before.all:
        self.worker = _RestoredThenRefreshed()

    with after.all:
        self.worker.removed()

    with it("should let go of the nodes it restored from that file once the refresh answered"):
        expect(self.worker.restored_alive).to(equal([]))

    with it("should hold no second copy of the file's nodes or edges as its last answer"):
        expect(self.worker.answer_copies).to(equal([]))

    with context("that refreshed the file again, unchanged"):
        with it("should answer no node of it changed"):
            expect([node.name for node in self.worker.second.practices["clean_engineering"].nodes]).to(equal([]))

        with it("should answer no edge of it changed"):
            expect([edge.child for edge in self.worker.second.practices["clean_engineering"].edges]).to(equal([]))


_STORY_MAP_FILE = ".context/story-map.md"
_STORY_MAP = "# (E) Sell Books\n\n## (E) Take Orders\n\n### (S) Customer --> Gift Order\n\n### (S) Customer --> Pay Order\n"


class _StoryRenamedSinceTheAnswer:
    """A throwaway project's session graph, saved, so its saved file stands for it as a worker's last answer does, then a
    story of its story map renamed through the story's node tool, which writes the story map and changes the graph in
    place; and the order of the graph's next refresh in a kept worker, which reads no file of its own."""

    def __init__(self) -> None:
        self.project = ThrowawayProject()
        root = self.project.root
        (root / ".git").mkdir()
        (root / ".sessions" / "orders").mkdir(parents=True)
        (root / ".sessions" / "orders" / "session.json").write_text(json.dumps({"name": "orders"}), encoding="utf-8")
        (root / ".context").mkdir()
        (root / _STORY_MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        call = ToolCall({}, root)
        story_map = StoryMap.load(_STORY_MAP_FILE, call=call)
        self.graph = call.session.session_graph.graph
        stories = self.graph.practices.named("stories").reading.in_graph
        # Every node's rules not yet run, as after a restart, and one node's run after the answer (card e4ac104994da).
        self.not_run = sorted(node.node_id for node in stories.nodes())
        RulesNotRun(stories.root).add(set(), set(self.not_run))
        self.graph.save_json()
        self.answered = SavedGraph.from_graph(self.graph)
        self.graph.scope = self.graph.scope.refreshing([])
        self.first = BuildOrder.from_graph(self.graph, BuildTask(BuildStep.REFRESH, checks=False), Path("answer-0.json"))
        story_map.epics[0].epics[0].stories[1].rename("Settle Order")
        RulesNotRun(stories.root).run_for({self.not_run[0]})
        self.graph.scope = self.graph.scope.refreshing([])
        self.order = self.graph.build._order(BuildTask(BuildStep.REFRESH, checks=False), None)

    def carried_out_by_a_kept_worker(self) -> tuple[KeptGraph, GraphChanges]:
        """A kept worker that answered the graph as saved carrying out the order; it and what it answered."""
        folder = Path(SPEC_FOLDERS.made())
        try:
            answered = folder / "answer-0.json"
            answered.write_text(self.answered.text, encoding="utf-8")
            kept = KeptGraph()
            (folder / "first.json").write_text(_starting_from(self.first, answered).text, encoding="utf-8")
            kept.carry_out(str(folder / "first.json"), str(answered), str(folder / "changes-0.json"))
            (folder / "order.json").write_text(_starting_from(self.order, answered).text, encoding="utf-8")
            kept.carry_out(str(folder / "order.json"), str(folder / "answer-1.json"), str(folder / "changes-1.json"))
            return kept, GraphChanges.from_text((folder / "changes-1.json").read_text(encoding="utf-8"))
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def removed(self) -> None:
        self.project.close()


def _starting_from(order: BuildOrder, answered: Path) -> BuildOrder:
    """order as it starts from the worker's last answer at answered, which the kept worker holds once it answered it."""
    document = json.loads(order.text)
    document["state_file"], document["state_stamp"] = str(answered), None
    return BuildOrder(document)


def _story_names(saved: SavedGraph) -> list[str]:
    return sorted(node.name for node in saved.practices["stories"].nodes if node.type == "Story")


# Card 0ac705f75cda: each story.rename wrote the story map, and the next check's order told the kept worker to read the
# story map again, which read the Stories and UX practices again for it: about 16 s of a 20-25 s check of one code file.
with description("a refresh in a kept worker after a story's rename wrote the story map"):
    with before.all:
        self.renamed = _StoryRenamedSinceTheAnswer()
        self.kept, self.answer = self.renamed.carried_out_by_a_kept_worker()

    with after.all:
        self.renamed.removed()

    with it("should name none of the files the rename wrote for the worker to read again"):
        expect([Path(file).name for file in self.renamed.order.scope.named or []]).to(equal([]))

    with it("should send the worker the story map's nodes as the graph holds them, the story renamed"):
        expect(_story_names(self.renamed.order.edited_nodes.state)).to(equal(["Gift Order", "Settle Order"]))

    with it("should leave the worker holding the story renamed"):
        expect(sorted(node.name for node in self.kept._graph.practices.named("stories").reading.in_graph.nodes("Story"))).to(equal(["Gift Order", "Settle Order"]))

    with it("should answer the server no story it sent the worker"):
        expect([node.name for node in self.answer.practices["stories"].nodes if node.type == "Story"]).to(equal([]))

    # Card e4ac104994da: after a restart the rules not yet run name every node, and each edit's order carried the facts on
    # the practices' roots whole, 15 MB of its 24 MB on this repository.
    with it("should send the worker none of the facts on the practices' roots whole"):
        expect([practice.root_facts for practice in self.renamed.order.edited_nodes.state.practices.values()]).to(equal([{} for _ in self.renamed.order.edited_nodes.state.practices]))

    with it("should send the worker of the rules not yet run the node whose rules ran since its answer"):
        expect(sorted(self.renamed.order.edited_nodes.root_facts["stories"].rules_not_run.ran_nodes)).to(equal([self.renamed.not_run[0]]))

    with it("should leave the worker holding that node's rules run"):
        expect(self.renamed.not_run[0] in RulesNotRun(self.kept._graph.practices.named("stories").reading.in_graph.root).nodes).to(equal(False))

    with it("should leave the worker holding the rules of the other nodes not yet run"):
        expect(set(self.renamed.not_run[1:]) - RulesNotRun(self.kept._graph.practices.named("stories").reading.in_graph.root).nodes).to(equal(set()))
