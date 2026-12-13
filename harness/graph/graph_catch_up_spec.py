"""A graph held as it was saved, as a restarted cdd server holds a session's, caught up in the background: every file
changed since the save is read after the call answers, a batch at a time, giving way to the calls waiting for the graph,
and the graph is saved again once they are read (card 01e03b756548). The main session's saved graph was hours and 241
files behind, since a swapped-out server never saved it, and every restart and every check after it read them again."""

import shutil
import tempfile
import threading
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

# Enough files kept as saved that the two changed are under a quarter of them, which a current reads whole instead.
_KEPT = [f"shop/{name}.py" for name in ("cart", "till", "shelf", "stock", "price", "offer", "order", "refund")]
_CHANGED = "shop/basket.py"
_ADDED = "shop/receipt.py"
# A call the cdd server answers for a chat, whose builds run in a worker.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))
# How long a thread waits for another to get where an example needs it.
_SETTLE_SECONDS = 0.05


def _class_file(folder: Path, path: str, total: int = 1) -> None:
    name = Path(path).stem.capitalize()
    (folder / path).parent.mkdir(parents=True, exist_ok=True)
    (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return {total}\n", encoding="utf-8")


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])


def _saved_shop() -> Path:
    """A shop read whole and saved with its manifest, as a cdd server leaves a session's graph."""
    folder = Path(tempfile.mkdtemp(prefix="cdd-catch-up-"))
    for path in [*_KEPT, _CHANGED]:
        _class_file(folder, path)
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


class _PutOff:
    """A graph's put-off reads that note what each call put off, and read nothing."""

    def __init__(self) -> None:
        self.added: list[tuple[list[str], bool, bool]] = []

    def add(self, paths: list[str], checks: bool = True, saves: bool = False) -> None:
        self.added.append((list(paths), checks, saves))


def _restarted(folder: Path) -> tuple[Graph, _PutOff]:
    """The graph a restarted server holds for folder, from its saved file, whose put-off reads only note."""
    graph = _graph()
    graph.reads.open_saved(folder)
    put_off = graph.reads.put_off = _PutOff()
    return graph, put_off


def _named(folder: Path, added: list[tuple[list[str], bool, bool]]) -> list[str]:
    return sorted(Path(path).resolve().relative_to(folder.resolve()).as_posix() for paths, _checks, _saves in added for path in paths)


with description("a graph held as it was saved, caught up after a restart"):

    with before.all:
        self.folder = _saved_shop()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with no file changed since it was saved"):

        with it("should put off reading nothing"):
            graph, put_off = _restarted(self.folder)
            answering = CALLS_BEING_ANSWERED.answering(_FROM_A_CHAT)
            with answering:
                graph.reads.catch_up()
            expect(put_off.added).to(equal([]))

    with context("with a file changed and another added since it was saved"):

        with before.all:
            _class_file(self.folder, _CHANGED, total=2)
            _class_file(self.folder, _ADDED)

        with context("for a chat's call"):

            with before.all:
                self.graph, self.put_off = _restarted(self.folder)
                answering = CALLS_BEING_ANSWERED.answering(_FROM_A_CHAT)
                with answering:
                    self.graph.reads.catch_up()

            with it("should put off reading each file changed or added since"):
                expect(_named(self.folder, self.put_off.added)).to(equal([_CHANGED, _ADDED]))

            with it("should run no rules on them"):
                expect([checks for _paths, checks, _saves in self.put_off.added]).to(equal([False]))

            with it("should have the graph saved once they are read"):
                expect([saves for _paths, _checks, saves in self.put_off.added]).to(equal([True]))

        with context("for no chat, as a spec's or a command's call"):

            with it("should put off reading nothing, the next current reading them"):
                graph, put_off = _restarted(self.folder)
                graph.reads.catch_up()
                expect(put_off.added).to(equal([]))


def _given_way_while(graph: Graph, waiting) -> list[str]:
    """What happened, in order, when a read run in the background gave way, holding the graph's reads, while waiting
    waited on a thread of its own for the reads: waiting takes them and notes it, then the background read notes it
    has them back."""
    happened: list[str] = []
    reads = graph.reads

    def background() -> None:
        changing = reads.changing
        with reads.in_background(), changing:
            started.set()
            while not reads.changing.waiters:
                time.sleep(_SETTLE_SECONDS / 10)
            reads.give_way()
            happened.append("background read has the reads")

    started = threading.Event()
    runs = threading.Thread(target=background)
    runs.start()
    started.wait(1)
    waits = threading.Thread(target=waiting, args=(happened,))
    waits.start()
    runs.join(1)
    waits.join(1)
    return happened


def _call_takes_the_reads(graph: Graph):
    def call(happened: list[str]) -> None:
        changing = graph.reads.changing
        with changing:
            happened.append("call has the reads")
    return call


def _background_takes_the_reads(graph: Graph):
    def other(happened: list[str]) -> None:
        reads = graph.reads
        changing = reads.changing
        with reads.in_background(), changing:
            happened.append("other background read has the reads")
    return other


with description("a read of a graph run in the background, such as a catch-up after a restart"):

    with before.each:
        self.graph = _graph()

    with context("that a call waits for the graph's reads"):

        with it("should let the reads go until the call has taken them"):
            expect(_given_way_while(self.graph, _call_takes_the_reads(self.graph))).to(equal(["call has the reads", "background read has the reads"]))

    with context("while only another read run in the background waits for the reads"):

        with it("should keep the reads, since two of them giving way to each other would take turns for ever"):
            expect(_given_way_while(self.graph, _background_takes_the_reads(self.graph))).to(equal(["background read has the reads", "other background read has the reads"]))

    with context("on a thread not run in the background"):

        with it("should never have to give way"):
            changing = self.graph.reads.changing
            holder = threading.Thread(target=lambda: changing.__enter__() and time.sleep(_SETTLE_SECONDS) or changing.__exit__(None, None, None))
            with changing:
                holder.start()
                time.sleep(_SETTLE_SECONDS / 5)
                must = self.graph.reads.must_give_way
            holder.join()
            expect(must).to(equal(False))


with description("a graph caught up after a restart, saved once the catch-up is read"):

    with before.all:
        self.folder = _saved_shop()
        _class_file(self.folder, _CHANGED, total=3)
        self.graph = _graph()
        self.graph.reads.open_saved(self.folder)
        self.graph.reads.refresh([str(self.folder / _CHANGED)], apart=False, checks=False)
        self.saved = self.folder / ".context" / "graph.json"
        self.before = self.saved.stat().st_mtime_ns

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("while a build runs in a worker"):

        with before.all:
            build = self.graph.build
            guard = build._builds_apart_guard
            with guard:
                build._builds_apart += 1
            saving = threading.Thread(target=self.graph.reads.save_caught_up)
            saving.start()
            time.sleep(_SETTLE_SECONDS)
            self.written_while_building = self.saved.stat().st_mtime_ns != self.before
            with guard:
                build._builds_apart -= 1
            saving.join(5)

        with it("should not write the graph's file while the build runs"):
            expect(self.written_while_building).to(equal(False))

        with it("should write it once the build has ended"):
            expect(self.saved.stat().st_mtime_ns != self.before).to(equal(True))
