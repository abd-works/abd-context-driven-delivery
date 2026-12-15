"""A graph read whole for a chat's view with no saved graph to hold reads the practices the views read first, Stories
and UX, with no rules, answers the view, and reads the rest, with the rules, after it (*ViewsFirst*, card
6f6d1e9fadaa). These examples carry each build out in this process, as the graph's worker would, the read of the rest
held until let go, as a worker reading a large working copy takes minutes; ``views_first_heavy_spec`` times the real
thing on this repository."""

import shutil
import threading
from pathlib import Path
from types import SimpleNamespace

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import NodeChange
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep, ChangedMeanwhile
from harness.graph.node_batch import NodeBatch
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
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
        # As a worker's build lets the reads go (*WorkerBuild*): what other calls change meanwhile is read again after.
        build, meanwhile, reads = self._graph.build, ChangedMeanwhile(), self._graph.reads.changing
        with build.watched(meanwhile), reads.let_go():
            self.rest_began.set()
            self._let_go.wait(_WAIT_SECONDS)
        build._changed_meanwhile_kept(meanwhile)

    def let_go(self) -> None:
        self._let_go.set()


def _shop(folder: Path) -> Graph:
    """A shop of one class and a story map of one story, with no saved graph, opened by a graph of Stories and Clean
    Engineering that saves in a folder of its own."""
    (folder / ".context").mkdir(parents=True)
    (folder / _STORY_MAP).write_text("# Sell Items\n\n## Sell Item\n", encoding="utf-8")
    (folder / "shop").mkdir()
    (folder / "shop" / "cart.py").write_text("class Cart:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    return _opened(folder, "kept")


def _opened(folder: Path, kept: str) -> Graph:
    """A graph of Stories and Clean Engineering opened on folder, saving in its folder kept, with no saved graph there."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])
    graph.kept_in = folder / kept
    graph.kept_in.mkdir()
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


class _WaitsForTheRest:
    """The threads that waited for the rest of the graph to be read while it was, each by its name: each wait of the
    graph's *ViewsFirst* made once the practices read first are held, for what they do not hold."""

    def __init__(self, graph: Graph) -> None:
        self._views_first = graph.reads._views_first
        self._wait = self._views_first.wait
        self._waited: dict[str, threading.Event] = {}
        self._guard = threading.Lock()
        self._views_first.wait = self._waited_for

    def _waited_for(self, practices=None) -> None:
        if self._views_first.shows(["stories"]) and not (practices is not None and self._views_first.shows(practices)):
            self.of(threading.current_thread().name).set()
        self._wait(practices)

    def of(self, name: str) -> threading.Event:
        """The event set once the thread called name waits for the rest."""
        with self._guard:
            return self._waited.setdefault(name, threading.Event())


def _rest_threads_ended() -> None:
    """Wait for every read of the rest to end, what it does after its build included, as saving the graph again."""
    for thread in [thread for thread in threading.enumerate() if thread.name == "read-rest-of-graph"]:
        thread.join(_WAIT_SECONDS)


class _ClassToolsets:
    """The checkout's toolsets as the cdd server answers a batch's edits: every tool is published on a node class of
    Clean Engineering (``ModelNode.practice_class``), and its edit looks up the shop's classes on the graph, as a class's
    node tool finds its node."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self.classes: set[str] = set()

    def enrolled(self, tool: str) -> SimpleNamespace:
        return SimpleNamespace(toolset=SimpleNamespace(practice_class=CleanEngineering))

    def answer(self, tool: str, call: ToolCall) -> dict:
        self.classes = {node.name for node in self._graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass")}
        return {}


class _ChangesBesideTheRest:
    """A chat's view of Stories made current on the shop, the read of the rest held after it read the files; then, on a
    thread of its own, an edit renaming the story in the graph, as a node tool makes it while nothing else changes the
    graph (``GraphReads.unchanging``, ``changed_in_place``): the story map written and, when logged, the change kept
    in the graph's Change Log; then, each on a thread of its own, the calls that are no view or edit of Stories: a
    refresh of the shop's code; the check after the edit, which takes the graph's reads when they are free and refreshes
    the story map, joining the other checks' refreshes (``ChangedArtifact.check``); a batch of an edit of the shop's
    class (*NodeBatch*), which names the practices its edits change from their tools and looks up the class; and a read
    of the whole graph by a call holding the graph's reads already (``read_whole``)."""

    def __init__(self, folder: Path, logged: bool = True) -> None:
        self.folder = folder
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph, files_read_first=True)
        self.waits = _WaitsForTheRest(self.graph)
        self._logged = logged
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self.edited = self._started("edit", self._renamed)
        self.edited_before_the_rest = self.edited.wait(_EDIT_WAIT_SECONDS)
        self.toolsets = _ClassToolsets(self.graph)
        self.check_took_the_reads = False
        self.classes_read_whole: set[str] = set()
        self.refreshed = self._started("refresh", self._code_refreshed)
        self.checked = self._started("check", self._checked)
        self.batched = self._started("batch", self._batched)
        self.read_whole = self._started("whole", self._whole_read)
        self.waited = {name: self.waits.of(name).wait(_WAIT_SECONDS) for name in ("refresh", "check", "batch", "whole")}
        self.answered_before_the_rest = [event.is_set() for event in (self.refreshed, self.checked, self.batched, self.read_whole)]

    def _started(self, name: str, target) -> threading.Event:
        done = threading.Event()

        def run() -> None:
            target()
            done.set()

        threading.Thread(target=run, name=name, daemon=True).start()
        return done

    def _renamed(self) -> None:
        reads = self.graph.reads
        with reads.unchanging(["stories"]):
            reads.changed_in_place([self.folder / _STORY_MAP], self._renamed_in_graph, ["stories"])

    def _renamed_in_graph(self) -> bool:
        (self.folder / _STORY_MAP).write_text("# Sell Items\n\n## Sell One Item\n", encoding="utf-8")
        if self._logged:
            self.graph.changes.append(NodeChange("Story", "sell-items/sell-item", _STORY_MAP, "rename", {"name": "Sell One Item"}, practice="stories"))
        story = next(node for node in self.graph.practices.opened["stories"].reading.in_graph.nodes() if node.name == "Sell Item")
        story.name = "Sell One Item"
        return True

    def _code_refreshed(self) -> None:
        self.graph.reads.refresh([str(self.folder / "shop" / "cart.py")], apart=False, checks=False)

    def _checked(self) -> None:
        # As ChangedArtifact.check: the reads taken only when free, then the edited file refreshed, joining other checks.
        changing = self.graph.reads.changing
        self.check_took_the_reads = changing.take_if_free()
        if not self.check_took_the_reads:
            return
        try:
            self.graph.reads.refreshed([str(self.folder / _STORY_MAP)], self.folder / "kept" / "checked.json", apart=False, joins=True)
        finally:
            changing.release()

    def _batched(self) -> None:
        request = ToolRequest(tool="graph.batch", mcp_host=SimpleNamespace(checkout_toolsets=self.toolsets), answers_a_chat=True)
        NodeBatch(self.graph, ToolCall({}, self.folder, request)).answered([{"tool": "ooad-class.rename", "arguments": {}}])

    def _whole_read(self) -> None:
        reads = self.graph.reads
        with reads.changing:
            self.classes_read_whole = reads.read_whole(lambda graph: {node.name for node in graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass")})

    def rest_read(self) -> None:
        self.builds.let_go()
        for event in (self.edited, self.refreshed, self.checked, self.batched, self.read_whole):
            event.wait(_WAIT_SECONDS)
        _rest_threads_ended()
        self.whole_after = self.graph.reads.holds_whole_read
        stories = self.graph.practices.opened["stories"].reading.in_graph
        self.names_after = [node.name for node in stories.nodes()]
        self.ids_after = _ids_of(self.graph, "stories")
        self.graph.reads.saving.wait_until_saved()
        self.saved_text = self.graph.saved_file.path.read_text(encoding="utf-8")

    def read_whole_again(self) -> set[str]:
        """The Stories nodes' identities a whole read of the shop as it is now gives, in a graph of its own."""
        graph = _opened(self.folder, "again")
        builds = _BuildsInProcess(graph)
        builds.let_go()
        graph.reads.current(True)
        return _ids_of(graph, "stories")


class _EditBehindAWaitingEdit:
    """A chat's view of Stories made current on the shop, the read of the rest held; then, on a thread of its own, an
    edit of the shop's class, which waits for the rest; then, on another, an edit of the story, each made while nothing
    else changes the graph (``GraphReads.unchanging``)."""

    def __init__(self, folder: Path) -> None:
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph)
        self.waits = _WaitsForTheRest(self.graph)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self.class_edited, self.story_edited = threading.Event(), threading.Event()
        self.classes: list[str] = []
        threading.Thread(target=self._edited, args=("clean_engineering", self.class_edited), name="class-edit", daemon=True).start()
        self.class_edit_waited = self.waits.of("class-edit").wait(_WAIT_SECONDS)
        threading.Thread(target=self._edited, args=("stories", self.story_edited), name="story-edit", daemon=True).start()
        self.story_edited_before_the_rest = self.story_edited.wait(_EDIT_WAIT_SECONDS)
        self.class_edited_before_the_rest = self.class_edited.is_set()

    def _edited(self, practice: str, edited: threading.Event) -> None:
        reads = self.graph.reads
        with reads.unchanging([practice]):
            if practice == "clean_engineering":
                self.classes = [node.name for node in self.graph.practices.opened[practice].reading.in_graph.nodes("OoadClass")]
        edited.set()

    def rest_read(self) -> None:
        self.builds.let_go()
        self.class_edited.wait(_WAIT_SECONDS)
        _rest_threads_ended()


class _BatchOnTheShop:
    """A chat's batch of two edits on the shop with no saved graph, made in one ``GraphReads.unchanging`` naming Stories
    and Clean Engineering, as *NodeBatch* makes it: the story renamed, its node found by making the graph current for
    Stories, then the shop's class renamed, its node found by making the graph current for Clean Engineering; each change
    kept in the Change Log, and the files written once, when the last edit is made, as the batch holds its writes
    (``FileTexts.held``). Every build is carried out at once."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph)
        self.builds.let_go()
        reads = self.graph.reads
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            with reads.unchanging(["stories", "clean_engineering"]):
                reads.current(True, ["stories"], [folder / _STORY_MAP])
                reads.changed_in_place([folder / _STORY_MAP], self._story_renamed, ["stories"])
                reads.current(True, ["clean_engineering"], [folder / "shop" / "cart.py"])
                reads.changed_in_place([folder / "shop" / "cart.py"], self._class_renamed, ["clean_engineering"])
                (folder / _STORY_MAP).write_text("# Sell Items\n\n## Sell One Item\n", encoding="utf-8")
                (folder / "shop" / "cart.py").write_text("class Basket:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
        _rest_threads_ended()
        self.whole_after = reads.holds_whole_read
        self.stories_after = [node.name for node in self.graph.practices.opened["stories"].reading.in_graph.nodes()]
        self.classes_after = {node.name for node in self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass")}
        self.tasks = [(task.step, task.checks) for task in self.builds.tasks]
        reads.saving.wait_until_saved()
        self.saved_text = self.graph.saved_file.path.read_text(encoding="utf-8") if self.graph.saved_file.path.is_file() else ""

    def _story_renamed(self) -> bool:
        self.graph.changes.append(NodeChange("Story", "sell-items/sell-item", _STORY_MAP, "rename", {"name": "Sell One Item"}, practice="stories"))
        story = next(node for node in self.graph.practices.opened["stories"].reading.in_graph.nodes() if node.name == "Sell Item")
        story.name = "Sell One Item"
        return True

    def _class_renamed(self) -> bool:
        self.graph.changes.append(NodeChange("OoadClass", "shop/cart/Cart", "shop/cart.py", "rename", {"name": "Basket"}, practice="clean_engineering"))
        cart = next(node for node in self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass") if node.name == "Cart")
        cart.name = "Basket"
        return True


class _LoadBesideTheRest:
    """A chat's view of Stories made current on the shop, the read of the rest held; then, on a thread of its own, a load
    of Stories alone on the shop (``Graph.load_working_copy``), which chooses what the graph holds."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.graph = _shop(folder)
        self.builds = _BuildsInProcess(self.graph)
        self.waits = _WaitsForTheRest(self.graph)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            self.graph.reads.current(True, ["stories"], [folder / _STORY_MAP])
        self.builds.rest_began.wait(_WAIT_SECONDS)
        self.chosen_before = list(self.graph.practices.roots_by_key)
        self.loaded = threading.Event()
        threading.Thread(target=self._loaded, name="load", daemon=True).start()
        self.waited = self.waits.of("load").wait(_WAIT_SECONDS)
        self.loaded_before_the_rest = self.loaded.is_set()
        self.chosen_while_waiting = list(self.graph.practices.roots_by_key)

    def _loaded(self) -> None:
        self.graph.load_working_copy(str(self.folder), {"stories": "."})
        self.loaded.set()

    def rest_read(self) -> None:
        self.builds.let_go()
        self.loaded.wait(_WAIT_SECONDS)
        _rest_threads_ended()
        self.whole_after = self.graph.reads.holds_whole_read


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
    # Every other call waits for the rest, whether or not it holds the graph's reads already, as the check after an edit
    # holds them: a refresh made from a graph of Stories alone would be taken after the rest and saved as the whole graph.
    with context("that a story renamed while the rest is read, after the rest's read read its file"):
        with before.all:
            self.edit = _ChangesBesideTheRest(self.folder / "edited")

        with it("should answer the edit before the rest is read"):
            expect(self.edit.edited_before_the_rest).to(be_true)

        with it("should keep a refresh of the code waiting for the rest"):
            expect(self.edit.waited["refresh"]).to(be_true)

        with it("should let the check after the edit take the graph's reads, free while the rest's worker reads"):
            expect(self.edit.check_took_the_reads).to(be_true)

        with it("should keep the check after the edit, which holds the graph's reads, waiting for the rest"):
            expect(self.edit.waited["check"]).to(be_true)

        with it("should keep a batch of an edit of a class waiting for the rest"):
            expect(self.edit.waited["batch"]).to(be_true)

        with it("should keep a read of the whole graph by a call holding its reads waiting for the rest"):
            expect(self.edit.waited["whole"]).to(be_true)

        with it("should answer none of them before the rest is read"):
            expect(self.edit.answered_before_the_rest).to(equal([False, False, False, False]))

        with context("that the rest is read"):
            with before.all:
                self.edit.rest_read()

            with it("should hold the story under the name the edit gave it, once"):
                expect([name for name in self.edit.names_after if name in ("Sell Item", "Sell One Item")]).to(equal(["Sell One Item"]))

            with it("should hold the whole working copy"):
                expect(self.edit.whole_after).to(be_true)

            with it("should answer the refresh of the code"):
                expect(self.edit.refreshed.is_set()).to(be_true)

            with it("should answer the check after the edit"):
                expect(self.edit.checked.is_set()).to(be_true)

            with it("should find the shop's class for the batch of an edit of a class"):
                expect(self.edit.toolsets.classes).to(contain("Cart"))

            with it("should answer the read of the whole graph with the shop's class"):
                expect(self.edit.classes_read_whole).to(contain("Cart"))

            with it("should save the graph with the edit"):
                expect(self.edit.saved_text).to(contain("Sell One Item"))

            with it("should hold each Stories node under the identity a whole read gives it"):
                expect(self.edit.ids_after).to(equal(self.edit.read_whole_again()))

    # An edit made in place and kept in no Change Log, such as a move of a node's links, is read again from the files
    # the build noted it wrote while its worker read (``GraphBuild.read_again_after_build``).
    with context("that a story renamed in place, kept in no Change Log, while the rest is read after its read read its file"):
        with before.all:
            self.unlogged = _ChangesBesideTheRest(self.folder / "unlogged", logged=False)
            self.unlogged.rest_read()

        with it("should hold the story under the name the edit gave it, once"):
            expect([name for name in self.unlogged.names_after if name in ("Sell Item", "Sell One Item")]).to(equal(["Sell One Item"]))

    # A batch holds the graph's reads and the Change Log's turn from its first edit to its last, and its files are
    # written only after the last: a views-first read begun by its first edit would read the rest while the batch let
    # the reads go for its next edit, and read the first edit's file again before the batch wrote it.
    with context("that a batch of a Stories edit then a Clean Engineering edit made on it"):
        with before.all:
            self.batch = _BatchOnTheShop(self.folder / "batched")

        with it("should read the whole working copy in place, with the rules, reading nothing first"):
            expect(self.batch.tasks).to(equal([(BuildStep.READ, True)]))

        with it("should hold the story under the name the Stories edit gave it"):
            expect([name for name in self.batch.stories_after if name in ("Sell Item", "Sell One Item")]).to(equal(["Sell One Item"]))

        with it("should hold the class under the name the Clean Engineering edit gave it"):
            expect(self.batch.classes_after).to(contain("Basket"))

        with it("should hold the whole working copy"):
            expect(self.batch.whole_after).to(be_true)

        with it("should save the graph with the Stories edit"):
            expect(self.batch.saved_text).to(contain("Sell One Item"))

    with context("that a load choosing the practices made while the rest is read"):
        with before.all:
            self.load = _LoadBesideTheRest(self.folder / "loaded")

        with it("should keep the load waiting for the rest"):
            expect(self.load.waited).to(be_true)

        with it("should not answer the load before the rest is read"):
            expect(self.load.loaded_before_the_rest).to(equal(False))

        with it("should keep the practices the graph holds while it waits"):
            expect(self.load.chosen_while_waiting).to(equal(self.load.chosen_before))

        with context("that the rest is read"):
            with before.all:
                self.load.rest_read()

            with it("should answer the load"):
                expect(self.load.loaded.is_set()).to(be_true)

            with it("should hold the whole working copy"):
                expect(self.load.whole_after).to(be_true)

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

    # Seen on 2026-12-14: a description's edit waited two minutes for the rest of this repository holding the turn edits
    # take, so a story's edit, whose practice the graph held, waited the same two minutes behind it (card 9eb5fa46b8a1).
    with context("that a story edited behind an edit of a class that waits for the rest"):
        with before.all:
            self.behind = _EditBehindAWaitingEdit(self.folder / "behind")

        with it("should answer the story's edit before the rest is read"):
            expect(self.behind.story_edited_before_the_rest).to(be_true)

        with it("should keep the edit of the class waiting for the rest"):
            expect((self.behind.class_edit_waited, self.behind.class_edited_before_the_rest)).to(equal((True, False)))

        with context("that the rest is read"):
            with before.all:
                self.behind.rest_read()

            with it("should find the shop's class for the edit that waited"):
                expect(self.behind.classes).to(contain("Cart"))
