"""Heavy spec: a call from another chat answered while the cdd server takes the whole answer of the rest of a views-first
read (#228). A chat's call on a graph with nothing saved reads Stories and UX first, answers, then reads the rest of the
graph on the thread "read-rest-of-graph" (``GraphReads._read_rest``), whose worker writes the whole graph it built and
whose server takes that answer node by node (``GraphPractices.hold_file``). That take is Python in the interpreter every
chat shares, so it goes through ``BACKGROUND_RUNS.through`` and pauses between slices: a call beside it answers as if
alone, and no thread holds the interpreter for long. Two parts of it ran unpaused, each longer as the graph grows: the
violations given to their nodes once every node was made, and the heap settled after it, which listed every object the
answer made to count them. The project is generated in a throwaway folder: the example working
copy with its two largest modules copied ``COPIES`` times, a saved graph of about 24 MB, held to a memory budget for this
process and its worker together, since a heavy spec that read main's whole graph took 14 GB and starved the live server
(#227)."""

import os
import shutil
import threading
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.git.folder_deletion import FolderDeletion
from harness.graph.graph import Graph
from harness.graph.memory_spec_support import ProcessTreeMemory
from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
# How many times the example's two largest modules are copied: a whole answer of about 24 MB, taken in a few seconds.
COPIES = 40
COPIED = ("customer", "account-credentials")
# The longest a call beside the take may take by the clock; alone it takes about 10 ms.
CALL_BUDGET_SECONDS = 1.0
# The longest any thread may hold the interpreter: a watch thread asking for it every few milliseconds waits no longer.
HOLD_BUDGET_SECONDS = 1.0
# The most this process and its graph worker may hold at once while the graph is read.
MEMORY_BUDGET_MB = 2048
# The longest the thread reading the rest may run Python without pausing, as the server counts it (``THREAD_WAITS``):
# the take pauses every 2 ms (``GIVE_WAY_AFTER_SECONDS``), and the slow-call watch counts every second between pauses
# as held. Taken unpaused, the take ran here as one stretch of the whole take.
RUN_WITHOUT_PAUSE_BUDGET_SECONDS = 0.1
# How many system calls the call beside the take makes, as board.overview reads files: each gives the interpreter up,
# and a thread holding it without pausing makes the call wait to take it back after each.
CALL_FILE_LOOKS = 1000
_WATCHED_EVERY_SECONDS = 0.005


def generated_project() -> Path:
    """The example working copy, with no graph saved, and its two largest modules copied COPIES times."""
    folder = Path(SPEC_FOLDERS.made(prefix="rest-answer-")) / "input"
    copy_tree(_SAMPLE, folder)
    (folder / ".context" / "graph.json").unlink(missing_ok=True)
    for index in range(COPIES):
        for module in COPIED:
            shutil.copytree(folder / "src" / module, folder / "src" / f"{module}-copy{index}")
    return folder


class TakeWatched:
    """The rest of a views-first read of folder, its whole answer taken while a call from another chat is answered
    again and again beside it, and a watch thread asks for the interpreter every few milliseconds: the slowest call by
    the clock, how many calls were answered during the take, the longest the watch waited for the interpreter, and the
    longest the thread reading the rest ran Python without pausing, as the server counts it."""

    def __init__(self, folder: Path) -> None:
        self.graph = Graph()
        self._folder = folder
        self._taking = threading.Event()
        self._done = threading.Event()
        self.calls_during_take = 0
        self.slowest_call = 0.0
        self.longest_hold = 0.0
        self.longest_run_without_pause = 0.0

    def read(self) -> None:
        held_file = self.graph.practices.hold_file

        def taken(path):
            self._taking.set()
            try:
                return held_file(path)
            finally:
                self._taking.clear()

        self.graph.practices.hold_file = taken
        watch = threading.Thread(target=self._watched, name="interpreter-watch", daemon=True)
        calls = threading.Thread(target=self._called, name="call-from-another-chat", daemon=True)
        watch.start()
        calls.start()
        call = ToolCall(request=ToolRequest(tool="ux.render_story_canvas", answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            self.graph.load_drawing(self._folder, ["stories", "ux"], call)
        rest = next((thread for thread in threading.enumerate() if thread.name == "read-rest-of-graph"), None)
        if rest is not None:
            rest.join()
        self._done.set()
        watch.join()
        calls.join()

    def _watched(self) -> None:
        last = time.perf_counter()
        running_since: float | None = None
        while not self._done.is_set():
            time.sleep(_WATCHED_EVERY_SECONDS)
            now = time.perf_counter()
            self.longest_hold = max(self.longest_hold, now - last - _WATCHED_EVERY_SECONDS)
            last = now
            rest = next((thread for thread in threading.enumerate() if thread.name == "read-rest-of-graph"), None)
            if rest is None or rest.ident is None or THREAD_WAITS.is_waiting(rest.ident):
                running_since = None
                continue
            running_since = now if running_since is None else running_since
            self.longest_run_without_pause = max(self.longest_run_without_pause, now - running_since)

    def _called(self) -> None:
        looked_at = str(self._folder / "package.json")
        while not self._done.is_set():
            if not self._taking.wait(0.01):
                continue
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="board.overview", answers_a_chat=True))):
                began = time.perf_counter()
                for _ in range(CALL_FILE_LOOKS):
                    os.stat(looked_at)
                took = time.perf_counter() - began
            if self._taking.is_set():
                self.calls_during_take += 1
                self.slowest_call = max(self.slowest_call, took)
            time.sleep(0.02)


with description("the whole answer of the rest of a views-first read, taken by the cdd server beside a call from another chat") as self:
    with before.all:
        self.folder = generated_project()
        self.watched = TakeWatched(self.folder)
        with ProcessTreeMemory() as self.memory:
            self.watched.read()

    with after.all:
        self.watched.graph.build.stop_worker()
        FolderDeletion(self.folder.parent).delete_unheld()

    with it("should answer calls beside the take while it runs"):
        expect(self.watched.calls_during_take).to(be_above(0))

    with it("should answer each call beside the take within a second"):
        expect(self.watched.slowest_call).to(be_below(CALL_BUDGET_SECONDS))

    with it("should pause the read of the rest at least every tenth of a second"):
        expect(self.watched.longest_run_without_pause).to(be_below(RUN_WITHOUT_PAUSE_BUDGET_SECONDS))

    with it("should leave no thread holding the interpreter over a second"):
        expect(self.watched.longest_hold).to(be_below(HOLD_BUDGET_SECONDS))

    with it("should hold this process and its worker within the memory budget"):
        expect(self.memory.highest).to(be_below(MEMORY_BUDGET_MB))
