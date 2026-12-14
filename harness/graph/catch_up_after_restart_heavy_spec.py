"""A restarted cdd server catches its session's graph up in the background (card 01e03b756548). It holds the graph as it
was saved, reads every file changed since after the call that opened the session answers, a batch at a time in its kept
worker, giving way to the calls waiting for the graph, and saves the graph once they are read.

Seen on main, 2026-12-13: a validate waited 98.6 s for the graph's worker behind one put-off read of the 83 files changed
since the graph was saved, which took 179 s, and the main session's saved graph was hours and 241 files behind, since
no server swapped out by cdd.restart had saved it, so each restart, and the first check after it, read them again. These
examples run real reads in a real kept worker for a chat's call, on a copy of the Bookshop project grown to hold enough
code that the files changed are under the quarter a restart reads whole."""

import shutil
import threading
import time
from pathlib import Path

from expects import be_above, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_manifest import content_hash
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.process.process_ending import PROCESS_ENDING
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.folder_deletion import FolderDeletion
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_BOOKSHOP = Path(__file__).resolve().parents[2] / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
# Code files added to the Bookshop before its graph is saved, so the files changed after are under a quarter of those the
# graph reads, as a restart's are on a repository this size.
_SHELVES = [f"src/bookshop/shelf_{index}.py" for index in range(40)]
# More files changed while the server was down than the catch-up reads at once, so a call and a stop come between them.
_CHANGED = _SHELVES[:15]
# A code file the graph holds as saved, which a chat's check reads while the catch-up runs.
_CHECKED = _SHELVES[-1]
# How long the examples wait for the catch-up's first batch to reach the worker, and for the catch-up to end.
_STARTED_SECONDS = 60.0
_READ_SECONDS = 600.0
_FROM_A_CHAT = ToolRequest(answers_a_chat=True)


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])


def _shelf(folder: Path, path: str, books: int) -> None:
    name = Path(path).stem.title().replace("_", "")
    (folder / path).write_text(f"class {name}:\n    def books(self) -> int:\n        return {books}\n", encoding="utf-8")


def _saved_bookshop() -> Path:
    """A copy of the Bookshop with its shelves, read whole and saved with its manifest, as a cdd server leaves a
    session's graph."""
    folder = Path(SPEC_FOLDERS.made(prefix="catch-up-after-restart-")) / "bookshop"
    copy_tree(_BOOKSHOP, folder, ignore=shutil.ignore_patterns("graph.json"))
    for path in _SHELVES:
        _shelf(folder, path, 1)
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


def _saves_counted(graph: Graph) -> list[str]:
    """Each save graph writes in this process (``Graph.save_json``), noted as it starts: a restart's catch-up has the
    graph's kept worker write it instead, which took the server's interpreter 7 s on this repository (card a173d234a52f)."""
    saves: list[str] = []
    save_json = graph.save_json

    def counted(*arguments, **keywords):
        saves.append("save_json")
        return save_json(*arguments, **keywords)

    graph.save_json = counted
    return saves


def _saved_file(folder: Path) -> Path:
    return folder / ".context" / "graph.json"


def _checked_while_catching_up(graph: Graph, folder: Path) -> tuple[float, list[str]]:
    """Check _CHECKED for a chat's call, as the check after an edit does, once the catch-up's first batch is in the
    worker; answer the seconds the check took and the files the catch-up still had to read when it answered."""
    deadline = time.monotonic() + _STARTED_SECONDS
    while not graph.build.running_apart and time.monotonic() < deadline:
        time.sleep(0.01)
    checked = Path(SPEC_FOLDERS.made(prefix="catch-up-checked-")) / "checked.json"
    started = time.perf_counter()
    try:
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            graph.reads.refreshed([str(folder / _CHECKED)], checked, apart=True, joins=True)
        return time.perf_counter() - started, graph.reads.put_off.waiting
    finally:
        FolderDeletion(checked.parent).delete_unheld()


with description("a session's graph held as saved by a restarted server, with more files changed since than one batch"):

    with before.all:
        self.folder = _saved_bookshop()
        for path in _CHANGED:
            _shelf(self.folder, path, 2)
        self.restarted_at = time.time()
        time.sleep(0.05)
        self.graph = _graph()
        self.saved_in_process = _saves_counted(self.graph)
        self.graph.reads.open_saved(self.folder)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.catch_up()
        self.put_off_at_once = self.graph.reads.put_off.waiting

    with after.all:
        self.graph.reads.put_off.stop()
        self.graph.build.stop_worker()
        FolderDeletion(self.folder.parent).delete_unheld()

    with it("should put off reading every file changed since, to read after the call answers"):
        expect(sorted(Path(path).resolve().relative_to(self.folder.resolve()).as_posix() for path in self.put_off_at_once)).to(equal(sorted(_CHANGED)))

    with context("caught up in the background, while a chat's check of a file reads the graph"):

        with before.all:
            self.check_seconds, self.left_when_checked = _checked_while_catching_up(self.graph, self.folder)

        with it("should answer the check while the catch-up still has files to read, having waited for one batch at most"):
            expect(len(self.left_when_checked)).to(be_above(0))

        with context("once every file changed since is read"):

            with before.all:
                waited = threading.Thread(target=self.graph.reads.put_off.wait_until_read, daemon=True)
                waited.start()
                waited.join(_READ_SECONDS)
                self.reopened = _graph()
                self.reopened.reads.open_saved(self.folder)

            with it("should have saved the graph after the restart"):
                expect(_saved_file(self.folder).stat().st_mtime).to(be_above(self.restarted_at))

            with it("should have had its kept worker save it, writing no graph in the server's interpreter"):
                expect(self.saved_in_process).to(equal([]))

            with it("should have saved each changed file as it is now, so the next restart reads none of them again"):
                key = self.reopened.manifest.file_key
                kept = [path for path in _CHANGED if key.state_of(path).content_hash == content_hash(self.folder / path)]
                expect(kept).to(equal(_CHANGED))


def _catching_up(folder: Path, save_every_seconds: float | None = None) -> Graph:
    """The graph a restarted server holds for folder, catching up in the background for a chat's call, saving every
    save_every_seconds while it runs when given."""
    graph = _graph()
    graph.reads.open_saved(folder)
    if save_every_seconds is not None:
        graph.reads.put_off.save_every_seconds = save_every_seconds
    with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
        graph.reads.catch_up()
    return graph


def _read_some(graph: Graph, files: int) -> None:
    """Wait until the catch-up has read files of those it put off and reads the next one in its worker."""
    deadline = time.monotonic() + _READ_SECONDS
    while time.monotonic() < deadline:
        if len(graph.reads.put_off.waiting) <= len(_CHANGED) - files and graph.build.running_apart:
            return
        time.sleep(0.01)
    raise TimeoutError(f"the catch-up did not read {files} files")


def _kept_as_is(folder: Path) -> list[str]:
    """The changed files the graph saved in folder keeps as they are now, as the next server opens it."""
    reopened = _graph()
    reopened.reads.open_saved(folder)
    key = reopened.manifest.file_key
    return [path for path in _CHANGED if key.keeps_as_is(folder / path)]


# Card 4f01d4c31b2c: a server swapped out by cdd.restart stopped every worker, which failed the catch-up's build under
# way, so the graph was marked stale and nothing was saved; and a catch-up of 23 minutes saved only at its end.
with description("a session's graph catching up after a restart, when the server is told it is about to be stopped"):

    with before.all:
        self.folder = _saved_bookshop()
        for path in _CHANGED:
            _shelf(self.folder, path, 2)
        self.stopped_at = None
        self.graph = _catching_up(self.folder)
        _read_some(self.graph, 2)
        self.stopped_at = time.time()
        PROCESS_ENDING.stopping()
        self.left = sorted(Path(path).resolve().relative_to(self.folder.resolve()).as_posix() for path in self.graph.reads.put_off.waiting)
        self.kept = _kept_as_is(self.folder)

    with after.all:
        self.graph.build.stop_worker()
        FolderDeletion(self.folder.parent).delete_unheld()

    with it("should have files left to read when it was stopped"):
        expect(len(self.left)).to(be_above(0))

    with it("should save the graph as the stop comes"):
        expect(_saved_file(self.folder).stat().st_mtime).to(be_above(self.stopped_at))

    with it("should save each file the catch-up read as it is now"):
        expect(sorted(self.kept)).to(equal(sorted(set(_CHANGED) - set(self.left))))

    with it("should leave the graph not stale, as its worker's stop took nothing from it"):
        expect(self.graph.reads.stale_because).to(equal(None))


with description("a session's graph catching up after a restart for longer than the time between saves"):

    with before.all:
        self.folder = _saved_bookshop()
        for path in _CHANGED:
            _shelf(self.folder, path, 2)
        self.graph = _catching_up(self.folder, save_every_seconds=0)
        _read_some(self.graph, 3)
        # Restarted before the catch-up ends: the process is ended with nothing more saved.
        self.graph.reads.put_off.halt()
        self.graph.reads.put_off.wait_until_read()
        self.kept = _kept_as_is(self.folder)

    with after.all:
        self.graph.build.stop_worker()
        FolderDeletion(self.folder.parent).delete_unheld()

    with it("should have saved the files it read before the restart, so the next server reads only the rest"):
        expect(len(self.kept)).to(be_above(1))
