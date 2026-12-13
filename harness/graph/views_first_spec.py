"""A graph read whole for a chat's view with no saved graph to hold reads the practices the views read first, Stories
and UX, with no rules, answers the view, and reads the rest, with the rules, after it (*ViewsFirst*, card
6f6d1e9fadaa). These examples carry each build out in this process, as the graph's worker would, the read of the rest
held until let go, as a worker reading a large working copy takes minutes; ``views_first_heavy_spec`` times the real
thing on this repository."""

import shutil
import threading
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import NodeChange
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FROM_A_CHAT = ToolRequest(answers_a_chat=True)
_STORY_MAP = ".context/story-map.md"
# How long a spec waits on a thread it started, far longer than any example takes.
_WAIT_SECONDS = 10.0
# How long a spec waits for an edit it expects at once, long enough for any edit of a one-story map.
_EDIT_WAIT_SECONDS = 2.0


class _BuildsInProcess:
    """A graph's builds carried out in this process, as its worker would carry them out, each task kept; a build that
    runs the rules on a whole read, the read of the rest, held until let go, with the graph's reads let go of meanwhile
    when its task lets them go, as a worker's build does (*WorkerBuild*). With files_read_first, the read of the rest
    reads the files before it is held, as a worker that read them before an edit wrote one."""

    def __init__(self, graph: Graph, files_read_first: bool = False) -> None:
        self.tasks = []
        self.rest_began = threading.Event()
        self.rest_read = threading.Event()
        self._let_go = threading.Event()
        self._graph = graph
        build = graph.build

        def run(task, state=None) -> None:
            self.tasks.append(task)
            rest = task.step is BuildStep.READ and task.checks
            if rest and files_read_first:
                build._run_in_process(task, state)
            if rest:
                self._held(task)
            if not (rest and files_read_first):
                build._run_in_process(task, state)
            if rest:
                self.rest_read.set()

        build.run = run

    def _held(self, task) -> None:
        if not task.lets_reads_go:
            self.rest_began.set()
            self._let_go.wait(_WAIT_SECONDS)
            return
        reads = self._graph.reads.changing
        with reads.let_go():
            self.rest_began.set()
            self._let_go.wait(_WAIT_SECONDS)

    def let_go(self) -> None:
        self._let_go.set()


def _shop(folder: Path) -> Graph:
    """A shop of one class and a story map of one story, with no saved graph, opened by a graph of Stories and Clean
    Engineering that saves in a folder of its own."""
    (folder / ".context").mkdir(parents=True)
    (folder / _STORY_MAP).write_text("# Sell Items\n\n## Sell Item\n", encoding="utf-8")
    (folder / "shop").mkdir()
    (folder / "shop" / "cart.py").write_text("class Cart:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])
    kept = folder / "kept"
    kept.mkdir()
    graph.kept_in = kept
    graph.reads.open_saved(folder)
    return graph


def _ids_of(graph: Graph, key: str) -> set[str]:
    return {node.node_id for node in graph.practices.opened[key].reading.in_graph.nodes()}


class _ViewOfTheShop:
    """A chat's view of Stories made current on the shop, the read of the rest held; then a call naming Clean
    Engineering on a thread of its own, which waits for the rest."""

    def __init__(self, folder: Path) -> None:
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self.opened_while_viewed = list(self.graph.practices.opened)
        self.stories_first = _ids_of(self.graph, "stories")
        self.whole_while_viewed = self.graph.reads.holds_whole_read
        self.tasks_while_viewed = list(self.builds.tasks)
        self._code_view = threading.Thread(target=self._code_viewed, daemon=True)
        self.code_viewed = threading.Event()
        self._code_view.start()
        self.code_viewed_before_the_rest = self.code_viewed.wait(0.05)

    def _code_viewed(self) -> None:
        self.graph.reads.current(True, ["clean_engineering"])
        self.code_viewed.set()

    def rest_read(self) -> None:
        self.builds.let_go()
        self._code_view.join(_WAIT_SECONDS)
        self.whole_after = self.graph.reads.holds_whole_read
        self.stories_whole = _ids_of(self.graph, "stories")
        self.classes_after = {node.name for node in self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass")}
        self.saved = self.graph.saved_file.path.is_file()


class _DrawingOfTheShop:
    """A chat's view of Stories made current on the shop, the read of the rest held; then, on a thread of its own, a
    view that draws Stories and what it links to of the rest when the graph holds it, as the design canvas draws the
    classes its steps name, which asks to be called once the rest is read."""

    def __init__(self, folder: Path) -> None:
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph)
        self.called: list[str] = []
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self._answered = threading.Event()
        threading.Thread(target=self._drawn, daemon=True).start()
        self.answered_before_the_rest = self._answered.wait(_WAIT_SECONDS)
        self.shown_first = self.graph.reads.shows_first(["stories"])
        self._drawn_again = threading.Event()
        self.graph.reads.after_rest(self._again)
        self.called_before_the_rest = list(self.called)

    def _again(self) -> None:
        self.called.append("drawn again")
        self._drawn_again.set()

    def _drawn(self) -> None:
        self.graph.reads.current(True, drawn=["stories"])
        self._answered.set()

    def rest_read(self) -> None:
        self.builds.let_go()
        self._drawn_again.wait(_WAIT_SECONDS)
        self.shown_first_after = self.graph.reads.shows_first(["stories"])


class _EditOfTheShop:
    """A chat's view of Stories made current on the shop, the read of the rest held after it read the files; then, on a
    thread of its own, an edit renaming the story, as a node tool makes it while nothing else changes the graph
    (``GraphReads.unchanging``): the story map written and the change kept in the graph's Change Log; then, on another,
    a refresh of the shop's code."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph, files_read_first=True)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self.edited = threading.Event()
        self._edit = threading.Thread(target=self._renamed, daemon=True)
        self._edit.start()
        self.edited_before_the_rest = self.edited.wait(_EDIT_WAIT_SECONDS)
        self.refreshed = threading.Event()
        self._refresh = threading.Thread(target=self._code_refreshed, daemon=True)
        self._refresh.start()
        self.refreshed_before_the_rest = self.refreshed.wait(0.05)

    def _renamed(self) -> None:
        reads = self.graph.reads
        with reads.unchanging():
            (self.folder / _STORY_MAP).write_text("# Sell Items\n\n## Sell One Item\n", encoding="utf-8")
            self.graph.changes.append(NodeChange("Story", "sell-items/sell-item", _STORY_MAP, "rename", {"name": "Sell One Item"}, practice="stories"))
        self.edited.set()

    def _code_refreshed(self) -> None:
        self.graph.reads.refresh([str(self.folder / "shop" / "cart.py")], apart=False, checks=False)
        self.refreshed.set()

    def rest_read(self) -> None:
        self.builds.let_go()
        self._edit.join(_WAIT_SECONDS)
        self._refresh.join(_WAIT_SECONDS)
        self.whole_after = self.graph.reads.holds_whole_read
        self.names_after = {node.name for node in self.graph.practices.opened["stories"].reading.in_graph.nodes()}


with description("a graph read whole for a chat's view with no saved graph to hold") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="views-first-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that a view naming Stories made current, while the rest is read"):
        with before.all:
            self.view = _ViewOfTheShop(self.folder / "shop")

        with it("should hold the Stories nodes the story map gives"):
            expect(len(self.view.stories_first) > 1).to(be_true)

        with it("should hold only the practices read first"):
            expect(self.view.opened_while_viewed).to(equal(["stories"]))

        with it("should read them first with no rules and save nothing"):
            expect([(task.step, task.checks, task.saves) for task in self.view.tasks_while_viewed]).to(equal([(BuildStep.READ, False, False), (BuildStep.READ, True, True)]))

        with it("should not hold the whole working copy"):
            expect(self.view.whole_while_viewed).to(equal(False))

        with it("should keep a call naming Clean Engineering waiting"):
            expect(self.view.code_viewed_before_the_rest).to(equal(False))

        with context("that the rest is read"):
            with before.all:
                self.view.rest_read()

            with it("should answer the call naming Clean Engineering"):
                expect(self.view.code_viewed.is_set()).to(be_true)

            with it("should hold the whole working copy"):
                expect(self.view.whole_after).to(be_true)

            with it("should hold the code read with the rest"):
                expect(self.view.classes_after).to(contain("Cart"))

            with it("should hold each Stories node under the identity it was shown with"):
                expect(self.view.stories_whole).to(equal(self.view.stories_first))

            with it("should save the graph read whole"):
                expect(self.view.saved).to(be_true)

    # The design canvas draws Stories and UX, and the classes its steps name once the graph holds them.
    with context("that a view drawing Stories and what it links to of the rest made current, while the rest is read"):
        with before.all:
            self.drawing = _DrawingOfTheShop(self.folder / "drawn")

        with it("should be answered before the rest is read"):
            expect(self.drawing.answered_before_the_rest).to(be_true)

        with it("should be told the graph holds Stories alone, read first"):
            expect(self.drawing.shown_first).to(be_true)

        with it("should not yet call what waits for the rest"):
            expect(self.drawing.called_before_the_rest).to(equal([]))

        with context("that the rest is read"):
            with before.all:
                self.drawing.rest_read()

            with it("should call what waited for the rest, once"):
                expect(self.drawing.called).to(equal(["drawn again"]))

            with it("should be told the graph holds the rest"):
                expect(self.drawing.shown_first_after).to(equal(False))

    # A node tool's edit of a story or a screen goes ahead on what was read first; the read of the rest then reads again
    # the files the Change Log says were changed since, so the graph holds the edit whatever its worker read.
    with context("that a story renamed while the rest is read, after the rest's read read its file"):
        with before.all:
            self.edit = _EditOfTheShop(self.folder / "edited")

        with it("should answer the edit before the rest is read"):
            expect(self.edit.edited_before_the_rest).to(be_true)

        with it("should keep a refresh of the code waiting"):
            expect(self.edit.refreshed_before_the_rest).to(equal(False))

        with context("that the rest is read"):
            with before.all:
                self.edit.rest_read()

            with it("should hold the story under the name the edit gave it"):
                expect(self.edit.names_after).to(contain("Sell One Item"))

            with it("should hold the whole working copy"):
                expect(self.edit.whole_after).to(be_true)

            with it("should answer the refresh of the code"):
                expect(self.edit.refreshed.is_set()).to(be_true)

    with context("that a call for no chat made current"):
        with before.all:
            graph = _shop(self.folder / "no-chat")
            self.builds = _BuildsInProcess(graph)
            self.builds.let_go()
            graph.reads.current(True, ["stories"])
            self.whole = graph.reads.holds_whole_read

        with it("should read the whole working copy in one build before it answers"):
            expect([(task.step, task.checks) for task in self.builds.tasks]).to(equal([(BuildStep.READ, True)]))

        with it("should hold the whole working copy when it answers"):
            expect(self.whole).to(be_true)
