"""A big session graph the cdd server saves in its own process, as a restart's catch-up does, without holding the
interpreter every call shares (#217).

Seen on main, 2026-12-13, right after a restart: server-health.report held a cdd server thread over 10 s, beside
board.overview (4 s). Each save of the graph wrote its whole document with one ``json.dumps``, one call into C that held
the interpreter for seconds. This example runs a real save, timing the longest the interpreter was held from a thread
beside it."""

import shutil
import threading
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.graph.graph import Graph
from harness.graph.spec_support import shop_saved_with_copies
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How many copies of a shop of two classes the big saved graph holds: some sixty megabytes, whose save took a quarter of
# a second of the interpreter in one call.
_COPIES = 6000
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
    """A project whose saved graph, with its manifest, holds _COPIES copies of a shop of two classes, each in a folder of
    its own (``shop_saved_with_copies``)."""
    root = Path(SPEC_FOLDERS.made(prefix="restart-big-save-"))
    shop_saved_with_copies(root, _COPIES)
    return root


with description("a big session graph the cdd server saves in its own process, as a restart's catch-up does"):

    with before.all:
        self.root = _big_saved_shop()
        self.graph = Graph()
        self.graph.load_json(self.root)
        self.held = len(self.graph.practices.named("clean_engineering").reading.in_graph.nodes())
        with _LongestHold() as self.hold, BACKGROUND_RUNS.running("saving the graph caught up after a restart"):
            self.graph.save_json()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should save the big graph its saved file holds, restored the one way a restarted server opens it"):
        expect(self.held).to(be_above(_COPIES * 4))

    with it("should never hold the interpreter every call shares past its budget while it writes the file"):
        expect(self.hold.seconds).to(be_below(_HOLD_BUDGET_SECONDS))
