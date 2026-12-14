"""A cdd server restarted onto a session's saved graph hands its kept worker the graph it opened, and saves the graph
without holding the interpreter every call shares (#217).

Seen on main, 2026-12-13, right after a restart: server-health.report held a cdd server thread over 10 s, beside
board.overview (4 s). Reproduced on a throwaway server holding a copy of main's 223 MB saved graph: the new server opens
the saved graph while the server it replaces still runs; that one saves the same file again as it stops, so the file no
longer holds what the new server opened, and the catch-up's first refresh sent the worker the whole graph, written in
the server's own interpreter under the server's turn (``GraphBuild._order``); and each save of the graph wrote its whole
document with one ``json.dumps``, one call into C that held the interpreter for seconds. These examples run real builds
in a real kept worker for a chat's call, and a real save, timing the longest the interpreter was held from a thread
beside them."""

import json
import logging
import shutil
import threading
import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.git.folder_deletion import FolderDeletion
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_BOOKSHOP = Path(__file__).resolve().parents[2] / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
# A code file of the Bookshop the server it replaced changed and saved, and the restarted server's check reads again.
_SHELF = "src/bookshop/shelf.py"
_FROM_A_CHAT = ToolRequest(answers_a_chat=True)
# How many copies of a shop of two classes the big saved graph holds: some sixty megabytes, whose save took a quarter of
# a second of the interpreter in one call.
_COPIES = 6000
_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"
# The longest the save may hold the interpreter at once: a call beside it waits no longer than that for its turn.
_HOLD_BUDGET_SECONDS = 0.1
# How often the thread beside a save asks for the interpreter.
_PROBE_SECONDS = 0.002


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])


def _shelf(folder: Path, operation: str) -> None:
    (folder / _SHELF).write_text(f"class Shelf:\n    def {operation}(self) -> int:\n        return 1\n", encoding="utf-8")


def _saved_bookshop() -> Path:
    """A copy of the Bookshop with a shelf, read whole and saved with its manifest, as a cdd server leaves a session's
    graph."""
    folder = Path(SPEC_FOLDERS.made(prefix="restart-hand-over-")) / "bookshop"
    copy_tree(_BOOKSHOP, folder, ignore=shutil.ignore_patterns("graph.json"))
    _shelf(folder, "books")
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


def _saved_again_by_the_server_replaced(folder: Path) -> None:
    """The server a restart replaces, holding the same session's graph, reads a changed shelf and saves the graph as it
    stops, after the restarted server opened the file."""
    _shelf(folder, "shelved_books")
    replaced = _graph()
    replaced.reads.open_saved(folder)
    replaced.current()
    replaced.save_json()


class _WholeSends(logging.Handler):
    """The builds that sent the worker the whole graph, as the graph's build says in the log."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.said: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        if "sending the worker the whole graph" in record.getMessage():
            self.said.append(record.getMessage())


class _LongestHold:
    """The longest a thread asking for the interpreter every few milliseconds waited for it, while inside."""

    def __init__(self) -> None:
        self.seconds = 0.0
        self._stopped = threading.Event()

    def __enter__(self) -> "_LongestHold":
        self._thread = threading.Thread(target=self._probed, name="longest-hold-probe", daemon=True)
        self._thread.start()
        time.sleep(0.1)
        return self

    def __exit__(self, *exception: object) -> None:
        self._stopped.set()
        self._thread.join()

    def _probed(self) -> None:
        last = time.perf_counter()
        while not self._stopped.is_set():
            time.sleep(_PROBE_SECONDS)
            now = time.perf_counter()
            self.seconds = max(self.seconds, now - last - _PROBE_SECONDS)
            last = now


def _big_saved_shop() -> Path:
    """A project whose saved graph holds _COPIES copies of a shop of two classes, each in a folder of its own."""
    root = Path(SPEC_FOLDERS.made(prefix="restart-big-save-"))
    shop = root / "shop" / "src"
    shop.mkdir(parents=True)
    (shop / "cart.ts").write_text(_CART, encoding="utf-8")
    (shop / "till.ts").write_text(_TILL, encoding="utf-8")
    graph = Graph()
    graph.load_working_copy(str(root), {"clean_engineering": "shop"}, force=True)
    document = SavedGraph.from_graph(graph).document
    practice = document["practices"]["clean_engineering"]
    nodes, edges = json.dumps(practice["nodes"]), json.dumps(practice["edges"])
    practice["nodes"] = [node for index in range(_COPIES) for node in json.loads(nodes.replace("src/", f"src/copy{index}/"))]
    practice["edges"] = [edge for index in range(_COPIES) for edge in json.loads(edges.replace("src/", f"src/copy{index}/"))]
    SavedGraph.from_document(document).written_at(root / ".context" / "graph.json")
    return root


with description("a session's graph a restarted server opened, whose saved file the server it replaced saves again as it stops"):

    with before.all:
        self.folder = _saved_bookshop()
        self.graph = _graph()
        # Opened as a restarted server's warm opens it, for a chat's call.
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.open_saved(self.folder)
        _saved_again_by_the_server_replaced(self.folder)
        self.whole_sends = _WholeSends()
        logging.getLogger("harness.graph.graph_build").addHandler(self.whole_sends)
        try:
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
                self.graph.reads.refresh([str(self.folder / _SHELF)], apart=True)
        finally:
            logging.getLogger("harness.graph.graph_build").removeHandler(self.whole_sends)

    with after.all:
        self.graph.build.stop_worker()
        # The Bookshop is copied from the checkout with its folders' read-only flags, which a plain removal cannot delete.
        FolderDeletion(self.folder.parent).delete()

    with it("should send its worker the graph it opened, never the whole graph written in its own process"):
        expect(self.whole_sends.said).to(equal([]))

    with it("should hold the shelf as the refresh read it"):
        names = self.graph.reads.read_held(lambda graph: {node.name for node in graph.practices.held["clean_engineering"].reading.in_graph.nodes() if node.source_file == _SHELF})
        expect(sorted(names & {"books", "shelved_books"})).to(equal(["shelved_books"]))


def _whole_sends_of_a_refresh(graph: Graph, folder: Path) -> list[str]:
    """What the graph's build said of sending the worker the whole graph, while it refreshed the shelf for a chat's call."""
    whole_sends = _WholeSends()
    logging.getLogger("harness.graph.graph_build").addHandler(whole_sends)
    try:
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            graph.reads.refresh([str(folder / _SHELF)], apart=True)
    finally:
        logging.getLogger("harness.graph.graph_build").removeHandler(whole_sends)
    return whole_sends.said


# #225: after the restart that #217's copy fixed, a graph still came to stand on the shared saved file itself whenever no
# chat's call opened it: opened by a warm outside a call, or saved by its own server since. The server a restart
# replaced saved that file again as it ended, and the next refresh wrote the whole graph on the server's thread.
with description("a session's graph standing on its shared saved file, which the server a restart replaced saves again as it stops"):

    with after.each:
        self.graph.build.stop_worker()
        # The Bookshop is copied from the checkout with its folders' read-only flags, which a plain removal cannot delete.
        FolderDeletion(self.folder.parent).delete()

    with context("opened outside a chat's call"):

        with before.each:
            self.folder = _saved_bookshop()
            self.graph = _graph()
            self.graph.reads.open_saved(self.folder)
            _saved_again_by_the_server_replaced(self.folder)

        with it("should send its worker the graph it opened, never the whole graph written in its own process"):
            expect(_whole_sends_of_a_refresh(self.graph, self.folder)).to(equal([]))

    with context("saved by its own server since it was opened"):

        with before.each:
            self.folder = _saved_bookshop()
            self.graph = _graph()
            self.graph.reads.open_saved(self.folder)
            self.graph.save_json()
            _saved_again_by_the_server_replaced(self.folder)

        with it("should send its worker the graph it saved, never the whole graph written in its own process"):
            expect(_whole_sends_of_a_refresh(self.graph, self.folder)).to(equal([]))


with description("a big session graph the cdd server saves in its own process, as a restart's catch-up does"):

    with before.all:
        self.root = _big_saved_shop()
        self.graph = Graph()
        self.graph.reads.open_saved(self.root)
        with _LongestHold() as self.hold, BACKGROUND_RUNS.running("saving the graph caught up after a restart"):
            self.graph.save_json()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should never hold the interpreter every call shares past its budget while it writes the file"):
        expect(self.hold.seconds).to(be_below(_HOLD_BUDGET_SECONDS))
