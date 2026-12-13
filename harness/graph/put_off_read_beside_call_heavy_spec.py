"""A chat's call answers in its time while a graph reads the files a call put off (*PutOffReads*), in the background, in
its kept worker (#219). The worker reads, but the cdd server takes the worker's answer into the graph it holds: on the
main session's graph after a restart, three sessions' catch-ups each held a server thread running Python for 75 to 77 s,
reading hundreds of files one at a time, and board.overview, called beside them, held its thread over 10 s. Taking one
file's answer dropped the edges of its nodes by reading every edge of every node at either end, a class with thousands of
members among them, sorted them, and took the nodes in, without once giving way to a call (``BACKGROUND_RUNS.through``).

These examples hold a code file whose class has thousands of members, rename them all on disk, put off its read for a
chat's call, and time a call making as many system calls as board.overview does, again and again, while the graph reads
the file and takes its worker's answer."""

import os
import shutil
import threading
import time
from pathlib import Path

from expects import be_below, be_true, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.folder_deletion import FolderDeletion
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_BOOKSHOP = Path(__file__).resolve().parents[2] / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
_SHELVES = "src/bookshop/shelves.py"
_WARMED = "src/bookshop/order.py"
# How many members the class of _SHELVES holds: a class, module or file holding thousands of edges, as a code module of
# this repository does.
_MEMBERS = 20_000
# How many system calls each call makes, as board.overview makes about 3,000, each a moment the call lets go of the
# interpreter and waits to take it back.
_CALL_STATS = 3_000
# The longest a call may take while the read runs: alone it takes a few hundredths of a second. It waits out at most the
# one piece of the read that gives way to nothing, the collection of what taking the answer made, about 0.25 s for an
# answer of 20,000 members; it waited 1.3 to 1.5 s before, behind ten collections the answer set off and a whole settle.
_CALL_SECONDS = 0.5
_READ_SECONDS = 300.0
_FROM_A_CHAT = ToolRequest(answers_a_chat=True)


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])


def _shelves(folder: Path, member: str) -> None:
    methods = "".join(f"    def {member}_{index}(self) -> int:\n        return {index}\n\n" for index in range(_MEMBERS))
    (folder / _SHELVES).write_text(f"class Shelves:\n{methods}", encoding="utf-8")


def _saved_bookshop() -> Path:
    """A copy of the Bookshop with its shelves, read whole and saved with its manifest, as a cdd server leaves a
    session's graph."""
    folder = Path(SPEC_FOLDERS.made(prefix="put-off-beside-call-")) / "bookshop"
    copy_tree(_BOOKSHOP, folder, ignore=shutil.ignore_patterns("graph.json"))
    _shelves(folder, "books")
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


def _read_later(graph: Graph, path: Path) -> None:
    """Put off reading path, as a chat's call does, and wait until it is read."""
    with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
        graph.reads.read_later([str(path)])
    waited = threading.Thread(target=graph.reads.put_off.wait_until_read, daemon=True)
    waited.start()
    waited.join(_READ_SECONDS)


class _Calls:
    """A chat's calls, one after another on a thread of their own until stopped, each making ``_CALL_STATS`` system
    calls; the seconds each took."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._stopped = threading.Event()
        self.seconds: list[float] = []
        self._thread = threading.Thread(target=self._run, name="calls beside the read", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopped.set()
        self._thread.join(30)

    def _run(self) -> None:
        while not self._stopped.is_set():
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
                started = time.perf_counter()
                for _ in range(_CALL_STATS):
                    os.stat(self._folder)
                self.seconds.append(time.perf_counter() - started)
            time.sleep(0.01)


with description("a session's graph reading a file a chat's call put off, whose class holds thousands of members"):

    with before.all:
        self.folder = _saved_bookshop()
        self.graph = _graph()
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.open_saved(self.folder)
        # The worker is given the graph once, by a first read, as the warm after a start does.
        (self.folder / _WARMED).write_text((self.folder / _WARMED).read_text(encoding="utf-8") + "\n", encoding="utf-8")
        _read_later(self.graph, self.folder / _WARMED)
        _shelves(self.folder, "volumes")
        self.calls = _Calls(self.folder)
        self.calls.start()
        _read_later(self.graph, self.folder / _SHELVES)
        self.calls.stop()

    with after.all:
        self.graph.reads.put_off.stop()
        self.graph.build.stop_worker()
        FolderDeletion(self.folder.parent).delete_unheld()

    with context("while a chat's calls run beside the read"):

        with it("should read the file, holding its members as they are renamed"):
            nodes = self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes()
            members = {node.name for node in nodes if node.name.startswith("volumes_")}
            expect(len(members) == _MEMBERS).to(be_true)

        with it("should answer every call in its time, the read giving way to it"):
            expect(max(self.calls.seconds)).to(be_below(_CALL_SECONDS))
