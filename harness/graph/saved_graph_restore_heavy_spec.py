"""A saved graph restored by a warm read in the background of the cdd server, while the server answers other calls
(#210): a warm read restoring a 214 MB saved graph decoded it in one ``json.loads``, then walked the whole heap in one
collection, each a single call that holds the interpreter every thread shares, so board.overview, which reads a few
thousand small files, waited over 10 s. Each example restores a saved graph of tens of megabytes for real on a thread
of its own, as ``SessionGraph.warm`` does, while this thread answers a call that reads small files again and again."""

import json
import shutil
import tempfile
import threading
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

# The budget of a call answered beside the warm read: board.overview's.
_CALL_BUDGET_SECONDS = 0.1
# How many copies of the shop the saved graph holds: enough for tens of megabytes, which json.loads holds the
# interpreter for well over the budget.
_COPIES = 6000
_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"
# How many small files the call reads each time it is answered, as board.overview reads each ticket's files.
_FILES_READ = 30


def _saved_shop_copies(folder: Path, copies: int) -> int:
    """Save in folder's .context a graph holding copies of a shop of two classes, each copy in a folder of its own;
    the size of the file written."""
    shop = folder / "shop"
    (shop / "src").mkdir(parents=True)
    (shop / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
    (shop / "src" / "till.ts").write_text(_TILL, encoding="utf-8")
    graph = Graph()
    graph.load_files(str(shop), ["clean_engineering"], ["src"])
    document = SavedGraph.from_graph(graph).document
    practice = document["practices"]["clean_engineering"]
    nodes, edges = json.dumps(practice["nodes"]), json.dumps(practice["edges"])
    practice["nodes"] = [node for index in range(copies) for node in json.loads(nodes.replace("src/", f"src/copy{index}/"))]
    practice["edges"] = [edge for index in range(copies) for edge in json.loads(edges.replace("src/", f"src/copy{index}/"))]
    practice["source_root"] = str(folder)
    file = SavedGraph.from_document(document).written_at(folder / ".context" / "graph.json")
    return file.stat().st_size


class _CallsBeside:
    """A call answered again and again on this thread while a warm read restores the saved graph on another: each
    answer reads small files, as board.overview reads each ticket's, and keeps how long it took."""

    def __init__(self, folder: Path) -> None:
        self._files = [folder / "calls" / f"ticket{index}.json" for index in range(_FILES_READ)]
        for file in self._files:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps({"ticket": file.stem, "stage": "Implementation"}), encoding="utf-8")
        self.took: list[float] = []

    def answered_while(self, running: threading.Thread) -> None:
        while running.is_alive():
            began = time.perf_counter()
            for file in self._files:
                json.loads(file.read_text(encoding="utf-8"))
            self.took.append(time.perf_counter() - began)
            time.sleep(0.002)


with description("a saved graph of tens of megabytes restored by a warm read in the background") as self:
    with before.all:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-restore-heavy-"))
        self.size = _saved_shop_copies(self.folder, _COPIES)
        self.graph = Graph()
        self.calls = _CallsBeside(self.folder)

        def warm() -> None:
            with BACKGROUND_RUNS.running("warm-graph-restore-heavy-spec, restoring a big saved graph"):
                self.graph.reads.open_saved(self.folder)

        reading = threading.Thread(target=warm, name="warm-graph-restore-heavy-spec")
        reading.start()
        self.calls.answered_while(reading)
        reading.join()
        self.held = len(self.graph.practices.named("clean_engineering").reading.in_graph.nodes())

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should be a graph of tens of megabytes"):
        expect(self.size).to(be_above(30_000_000))

    with it("should hold every node it saved once restored"):
        expect(self.held).to(be_above(_COPIES * 4))

    with it("should answer the calls beside it many times while it restores"):
        expect(len(self.calls.took)).to(be_above(20))

    with it("should answer every call beside it within the call's budget"):
        expect(max(self.calls.took)).to(be_below(_CALL_BUDGET_SECONDS))
