"""A saved graph restored by a warm read in the background of the cdd server, while the server answers other calls
(#210): a warm read restoring a 214 MB saved graph decoded it in one ``json.loads``, then walked the whole heap in one
collection, each a single call that holds the interpreter every thread shares, so board.overview, which reads a few
thousand small files, waited over 10 s. Each example restores a saved graph of tens of megabytes for real on a thread
of its own, as ``SessionGraph.warm`` does, while this thread answers a call that reads small files again and again.

Right after a restart the server warms every open session's graph (#211): three restores of 100-200 MB each, all at
once, took turns with board.overview, which then took over 10 s by the clock though its own Python takes a fraction
of a second. The last examples restore three saved graphs of over 60 MB at once, each as a session's warm read does,
while this thread answers one call as board.overview does, at once.

A call gave way to the restore only in its first second (#211), so board.overview, running a little longer, held a
thread over 10 s beside one restore after a restart (#213). The last examples restore one session's saved graph while
this thread answers board.overview again and again, each answer counted as past its first second.

Each saved graph is written as a server saves it, with the manifest of the files it read, and restored by ``load_json``,
the one way a restarted server opens a graph: under the graph's reads, its manifest checked, its rules held as run as
saved, so the restore timed is the one production makes, not a lighter one."""

import json
import shutil
import threading
import time
from pathlib import Path
from unittest.mock import patch

from expects import be_above, be_below, be_none, equal, expect
from mamba import after, before, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.spec_support import shop_saved_with_copies
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# The budget of a call answered beside the warm read: board.overview's.
_CALL_BUDGET_SECONDS = 0.1
# How many copies of the shop the saved graph holds: enough for tens of megabytes, which json.loads holds the
# interpreter for well over the budget.
_COPIES = 6000
# How many small files the call reads each time it is answered, as board.overview reads each ticket's files.
_FILES_READ = 30
# The sessions open when the server starts, each with a saved graph of over 60 MB: enough copies of the shop for that.
_SESSIONS = 3
_SESSION_COPIES = 12_000
# How many small files board.overview reads in one answer (#207), and the longest it may take by the clock right after
# a start, beside the warm reads.
_OVERVIEW_FILES_READ = 3000
_OVERVIEW_BUDGET_SECONDS = 1.0


def _saved_shop_copies(folder: Path, copies: int) -> int:
    """Save in folder's .context, with its manifest, a graph holding copies of a shop of two classes, each copy in a
    folder of its own (``shop_saved_with_copies``); the size of the file written."""
    return shop_saved_with_copies(folder, copies).stat().st_size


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


class _RestoresAtOnce:
    """The saved graph of each of several sessions, restored at once as the server's warm-up restores the open
    sessions' graphs: each on a thread of its own, a run in the background that waits its turn among the others
    (``BACKGROUND_RUNS.one_at_a_time``), as ``SessionGraph.warm`` does, by ``load_json``, the one way a graph is opened.
    Keeps the most restores that ran at one time, and why each saved graph was not held, none when it was."""

    def __init__(self, folders: list[Path]) -> None:
        self.graphs = [Graph() for _ in folders]
        self.most_at_once = 0
        self.dropped: list = []
        self._now = 0
        self._guard = threading.Lock()
        self._threads = [threading.Thread(target=self._restored, args=(graph, folder), name=f"warm-graph-{folder.name}") for graph, folder in zip(self.graphs, folders)]

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def join(self) -> None:
        for thread in self._threads:
            thread.join()

    def _restored(self, graph: Graph, folder: Path) -> None:
        with BACKGROUND_RUNS.running(f"warm-graph-{folder.name}, restoring a big saved graph"), BACKGROUND_RUNS.one_at_a_time():
            with self._guard:
                self._now += 1
                self.most_at_once = max(self.most_at_once, self._now)
            try:
                self.dropped.append(graph.load_json(folder))
            finally:
                with self._guard:
                    self._now -= 1

    def running(self) -> bool:
        return any(thread.is_alive() for thread in self._threads)

    def held(self) -> list[int]:
        return [len(graph.practices.named("clean_engineering").reading.in_graph.nodes()) for graph in self.graphs]


def _overview_answered(folder: Path) -> float:
    """The seconds by the clock one call takes, answered as board.overview is, reading thousands of small files."""
    files = [folder / "board" / f"ticket{index}.json" for index in range(_OVERVIEW_FILES_READ)]
    began = time.perf_counter()
    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="board.overview", answers_a_chat=True))):
        for file in files:
            json.loads(file.read_text(encoding="utf-8"))
    return time.perf_counter() - began


def _moved(text: str, first: Path, folder: Path) -> str:
    """The text of the saved graph of first as the saved graph of folder: each path naming first, as the practices' roots
    write it and as the manifest's project does, naming folder, so ``load_json`` on folder holds it as its own."""
    for written in (json.dumps(str(first))[1:-1], first.as_posix()):
        text = text.replace(written, json.dumps(str(folder))[1:-1] if "\\" in written else folder.as_posix())
    return text


def _sessions_saved(root: Path) -> list[Path]:
    """The folders of the sessions open at a start, each holding a saved graph of over 60 MB, with its manifest, and the
    shop it was read from; and the board's files."""
    first = root / "session0"
    _saved_shop_copies(first, _SESSION_COPIES)
    folders = [first]
    for index in range(1, _SESSIONS):
        folder = root / f"session{index}"
        (folder / ".context").mkdir(parents=True)
        text = (first / ".context" / "graph.json").read_text(encoding="utf-8")
        (folder / ".context" / "graph.json").write_text(_moved(text, first, folder), encoding="utf-8")
        copy_tree(first / "shop", folder / "shop")
        folders.append(folder)
    _board_written(root)
    return folders


def _board_written(root: Path) -> None:
    """The board's small files, which board.overview reads (``_overview_answered``)."""
    for index in range(_OVERVIEW_FILES_READ):
        file = root / "board" / f"ticket{index}.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"ticket": file.stem, "stage": "Implementation"}), encoding="utf-8")


def _overviews_answered_while(restores: _RestoresAtOnce, root: Path) -> list[float]:
    """The seconds by the clock each board.overview took, answered again and again while restores run, each counted as
    a call past its first second (#213)."""
    took: list[float] = []
    with patch("harness.agent_tools.thread_waits.CALLS_GO_FIRST_SECONDS", 0.0):
        restores.start()
        while restores.running():
            took.append(_overview_answered(root))
    restores.join()
    return took


with description("a saved graph of tens of megabytes restored by a warm read in the background") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="restore-heavy-"))
        self.size = _saved_shop_copies(self.folder, _COPIES)
        self.graph = Graph()
        self.calls = _CallsBeside(self.folder)

        def warm() -> None:
            with BACKGROUND_RUNS.running("warm-graph-restore-heavy-spec, restoring a big saved graph"):
                self.dropped = self.graph.load_json(self.folder)

        reading = threading.Thread(target=warm, name="warm-graph-restore-heavy-spec")
        reading.start()
        self.calls.answered_while(reading)
        reading.join()
        self.held = len(self.graph.practices.named("clean_engineering").reading.in_graph.nodes())

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should be a graph of tens of megabytes"):
        expect(self.size).to(be_above(30_000_000))

    with it("should hold the saved graph as saved, through the one way a graph is opened, dropping it for no reason"):
        expect(self.dropped).to(be_none)

    with it("should hold every node it saved once restored"):
        expect(self.held).to(be_above(_COPIES * 4))

    with it("should answer the calls beside it many times while it restores"):
        expect(len(self.calls.took)).to(be_above(20))

    with it("should answer every call beside it within the call's budget"):
        expect(max(self.calls.took)).to(be_below(_CALL_BUDGET_SECONDS))


with description("the saved graphs of three open sessions, each over 60 MB, restored as the server starts") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="restores-heavy-"))
        self.folders = _sessions_saved(self.root)
        self.sizes = [(folder / ".context" / "graph.json").stat().st_size for folder in self.folders]
        self.restores = _RestoresAtOnce(self.folders)
        self.restores.start()
        self.overview_took = _overview_answered(self.root)
        self.restores.join()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be graphs of over 60 MB each"):
        expect(min(self.sizes)).to(be_above(60_000_000))

    with it("should answer board.overview, asked at once, within a second by the clock"):
        expect(self.overview_took).to(be_below(_OVERVIEW_BUDGET_SECONDS))

    with it("should restore one session's graph at a time"):
        expect(self.restores.most_at_once).to(be_below(2))

    with it("should hold each session's saved graph as saved, dropping none for any reason"):
        expect(self.restores.dropped).to(equal([None] * _SESSIONS))

    with it("should hold every node each saved once restored"):
        expect(min(self.restores.held())).to(be_above(_SESSION_COPIES * 4))


with description("a session's saved graph of over 60 MB restored beside board.overview past its first second") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="restore-old-call-heavy-"))
        folder = self.root / "session0"
        self.size = _saved_shop_copies(folder, _SESSION_COPIES)
        _board_written(self.root)
        self.restore = _RestoresAtOnce([folder])
        self.took = _overviews_answered_while(self.restore, self.root)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be a graph of over 60 MB"):
        expect(self.size).to(be_above(60_000_000))

    with it("should answer board.overview again and again while it restores"):
        expect(len(self.took)).to(be_above(3))

    with it("should answer each board.overview within a second by the clock"):
        expect(max(self.took)).to(be_below(_OVERVIEW_BUDGET_SECONDS))

    with it("should hold the saved graph as saved, dropping it for no reason"):
        expect(self.restore.dropped).to(equal([None]))

    with it("should hold every node it saved once restored"):
        expect(min(self.restore.held())).to(be_above(_SESSION_COPIES * 4))
