"""A node load after a restart reads only the files it names before it answers (card b9893a823107). A restarted cdd
server holds the session's graph as it was saved and checks each practice against its files once, the first time a view
or a node load of it asks; the files changed elsewhere since the save, such as story tests other chats committed or
deleted while no server held the graph, are read after the call answers, in a worker. Seen on main, 2026-12-11: a
step.rename waited four minutes while a cold worker, sent the whole graph, read every practice again for two deleted
story tests. These examples run real reads and a real worker for a chat's call, on a copy of the Bookshop project."""

import shutil
import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_manifest import content_hash
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_BOOKSHOP = Path(__file__).resolve().parents[2] / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
_NAMED = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
_CHANGED_ELSEWHERE = "story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md"
_DELETED_ELSEWHERE = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
# A node edit answers the person within a second, its load of the graph included.
_NODE_LOAD_SECONDS = 1.0


def _graph() -> Graph:
    return Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])


def _saved_bookshop() -> Path:
    """A copy of the Bookshop read whole and saved with its manifest, as a cdd server leaves a session's graph."""
    folder = Path(SPEC_FOLDERS.made(prefix="node-load-after-restart-")) / "bookshop"
    copy_tree(_BOOKSHOP, folder, ignore=shutil.ignore_patterns("graph.json"))
    graph = _graph()
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return folder


def _appended(folder: Path, name: str, text: str) -> None:
    path = folder / name
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


class WorkerBuilds:
    """How many builds a graph sends to its worker process, counted as each is sent."""

    def __init__(self, graph: Graph) -> None:
        self.count = 0
        build = graph.build
        run_apart = build._run_apart

        def counted(task, state):
            self.count += 1
            return run_apart(task, state)

        build._run_apart = counted


with description("a node load made by a chat's call after a restart") as self:

    with before.all:
        self.folder = _saved_bookshop()
        _appended(self.folder, _NAMED, "\nA Customer adds a Book they have not added before.\n")
        _appended(self.folder, _CHANGED_ELSEWHERE, "\nA quantity of none takes the line out of the Cart.\n")
        (self.folder / _DELETED_ELSEWHERE).unlink()
        self.graph = _graph()
        self.graph.reads.open_saved(self.folder)
        self.workers = WorkerBuilds(self.graph)

    with after.all:
        self.graph.reads.put_off.stop()
        self.graph.build.stop_worker()
        shutil.rmtree(self.folder.parent, ignore_errors=True)

    with context("that names a story test changed since the graph was saved, with others changed and deleted elsewhere"):

        with before.all:
            started = time.perf_counter()
            with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                self.graph.reads.current(True, ["stories"], [self.folder / _NAMED])
            self.seconds = time.perf_counter() - started
            self.workers_before_answer = self.workers.count
            self.manifest_at_answer = self.graph.manifest

        with it("should answer within a second"):
            expect(self.seconds).to(be_below(_NODE_LOAD_SECONDS))

        with it("should send no build to a worker before it answers"):
            expect(self.workers_before_answer).to(equal(0))

        with it("should hold the story test it names as it is now"):
            expect(self.manifest_at_answer.file_key.state_of(_NAMED).content_hash).to(equal(content_hash(self.folder / _NAMED)))

        with context("then the files changed elsewhere read after it answers"):

            with before.all:
                self.graph.reads.put_off.wait_until_read()

            with it("should hold the story test changed elsewhere as it is now"):
                expect(self.graph.manifest.file_key.state_of(_CHANGED_ELSEWHERE).content_hash).to(equal(content_hash(self.folder / _CHANGED_ELSEWHERE)))

            with it("should no longer keep the story test deleted elsewhere"):
                expect(_DELETED_ELSEWHERE in self.graph.manifest.file_key.paths).to(equal(False))

            with it("should hold no node read from the story test deleted elsewhere"):
                stories = self.graph.practices.named("stories").reading.in_graph
                expect(stories.loading.holds_any_of([(self.folder / _DELETED_ELSEWHERE).resolve()])).to(equal(False))
