"""A big session graph the cdd server saves in its own process, as a restart's catch-up does, without holding the
interpreter every call shares (#217).

Seen on main, 2026-12-13, right after a restart: server-health.report held a cdd server thread over 10 s, beside
board.overview (4 s). Each save of the graph wrote its whole document with one ``json.dumps``, one call into C that held
the interpreter for seconds. This example runs a real save, timing the longest the interpreter was held from a thread
beside it."""

import json
import shutil
import threading
import time
from pathlib import Path

from expects import be_below, expect
from mamba import after, before, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.graph.spec_support import restored_as_saved
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How many copies of a shop of two classes the big saved graph holds: some sixty megabytes, whose save took a quarter of
# a second of the interpreter in one call.
_COPIES = 6000
_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"
# The longest the save may hold the interpreter at once: a call beside it waits no longer than that for its turn.
_HOLD_BUDGET_SECONDS = 0.1
# How often the thread beside a save asks for the interpreter.
_PROBE_SECONDS = 0.002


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
    graph.load_files(str(root), ["clean_engineering"], ["shop"])
    document = SavedGraph.from_graph(graph).document
    practice = document["practices"]["clean_engineering"]
    nodes, edges = json.dumps(practice["nodes"]), json.dumps(practice["edges"])
    practice["nodes"] = [node for index in range(_COPIES) for node in json.loads(nodes.replace("src/", f"src/copy{index}/"))]
    practice["edges"] = [edge for index in range(_COPIES) for edge in json.loads(edges.replace("src/", f"src/copy{index}/"))]
    SavedGraph.from_document(document).written_at(root / ".context" / "graph.json")
    return root


with description("a big session graph the cdd server saves in its own process, as a restart's catch-up does"):

    with before.all:
        self.root = _big_saved_shop()
        self.graph = Graph()
        restored_as_saved(self.graph, self.root)
        with _LongestHold() as self.hold, BACKGROUND_RUNS.running("saving the graph caught up after a restart"):
            self.graph.save_json()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should never hold the interpreter every call shares past its budget while it writes the file"):
        expect(self.hold.seconds).to(be_below(_HOLD_BUDGET_SECONDS))
