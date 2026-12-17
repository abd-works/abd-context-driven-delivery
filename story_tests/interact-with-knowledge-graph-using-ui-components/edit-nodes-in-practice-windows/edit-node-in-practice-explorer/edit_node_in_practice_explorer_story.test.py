from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent))

from expects import be_below, contain, equal, expect

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import DRAWIO, EPIC, FILES, JAVASCRIPT, MAP, MODEL, ONE_BOOK, OTHER_STORY, PYTHON, SCENARIOS, SESSION, STORY, TOOLSETS, TYPESCRIPT
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.refused_writes_spec_support import writes_refused
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_target import InstallTarget
from harness.installation.language_adapter import LanguageAdapters
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ThrowawayProject
from story_test import and_, background, but_, given, scenario, story, then, when
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, whose steps the board reads

# The Knowledge Graph app's edits are proven in node-graph-view.test.tsx: each entry calls its node's generated client,
# whose route makes the node tool's call. The steps here make those calls as the app's server makes them, for the chat
# that opened the page, on the Bookshop the Stories practice's own edit specs share (edited_bookshop.py), its story map
# active in markdown and drawio. Every pane reads what these answer: the Knowledge Graph's tree reads session.graph_trees
# and session.graph_branch, the Story Editor reads story-map.show every two seconds.

FILL_CART = f"{EPIC}/fill-cart"
CHECK_OUT = f"{EPIC}/check-out"
SESSION_NAME = "shop"
CHAT = "knowledge-graph-chat"
# The toolsets the cdd server serves beside the Bookshop's: the session's, the ticket's, whose board says which stage
# a session's ticket stands in, the stage its guidance selection shows before anyone chooses one, and DDD's, whose
# domain model of the shop holds the aggregate Cart.
_DDD = "cdd_guidance.practices.ddd.model"
_REPO = next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent
SERVED_BESIDE = ("space.session.session:Session", "space.kanban.ticket:Ticket", f"{_DDD}.building_blocks:DomainClass", f"{_DDD}.nodes:Aggregate", f"{_DDD}.nodes:BoundedContext")
# The class Cart of the shop's domain model, the only root of its aggregate, which holds CartLine too.
CART = "ordering/cart/cart"
# The stage chips pressed on the guidance panel, in order, each with whether it is pressed alone: Specification alone,
# then Discovery beside it, so the panes show the story map's nodes and the scenarios' whatever stage the ticket is in.
SHOWN_STAGES = (("specification", True), ("discovery", False))
# The longest an edit and the tree read after it may take, as the scenario's Then sets it.
SHOWN_WITHIN_SECONDS = 1.0
# The languages the shop's story tests are written in, each a file of Add Book To Cart's story test.
STORY_TEST_LANGUAGES = ("python", "typescript", "javascript")
# The steps of the scenario Add one book as the tree draws them, each after its keyword.
ONE_BOOK_STEPS = ["given the **Customer** has an empty Cart", "when the Customer adds Tiny Tales", "then the Cart total is 5"]


# Each row of the outline A node of any practice is renamed in the Node Editor through its practice's client: the folder
# the installer writes its node type's adapters to, the file's name, the generated classes' prefix, its tools' name, and
# the type the knowledge graph holds the row's node as, which the generated kind registers the node's view under.
PRACTICE_NODES = {
    "screen": ("practices/ux/model", "screen", "Screen", "screen", "Screen"),
    "aggregate": ("practices/ddd/model", "aggregate", "Aggregate", "aggregate", "Aggregate"),
    "class": ("practices/clean_engineering/model", "ooad-class", "OoadClass", "ooad-class", "OoadClass"),
    "context": ("practices/bdd/model", "context", "Context", "context", "Context"),
    "background": ("practices/stories/model", "background", "Background", "background", "Background"),
    # A step is held as the Given, When or Then it is, never as a plain Step.
    "step": ("practices/stories/model", "step", "Step", "step", "Then"),
}
# Those node types' toolsets, with the toolsets whose data theirs names.
_PRACTICE_NODE_TOOLSETS = (
    "cdd_guidance.practices.ux.model.nodes:Screen",
    f"{_DDD}.nodes:Aggregate",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.bdd.model.nodes:Context",
    "cdd_guidance.practices.stories.model.story_map:Background",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
)


def _practice_node_adapters() -> dict[str, str]:
    """The TypeScript the installer writes for the practice node types the Knowledge Graph edits, by each file's path
    under the language adapters' folder, as an install of this repository writes them."""
    made = SPEC_FOLDERS.since()
    try:
        install = Path(SPEC_FOLDERS.made(prefix="practice-node-adapters-"))
        adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), install), RepositoryToolsets(_REPO))
        for toolset in _PRACTICE_NODE_TOOLSETS:
            adapters.record(ToolsetReference.parsed(toolset).made())
        root = install / "language-adapters/typescript"
        return {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8") for path in adapters.write_all()}
    finally:
        made.remove()


class _ChatSentTo:
    """The chat that opened the page, faked where the session reaches it (Chat.load): each message it is sent, kept."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send(self, kind: str, text: str) -> None:
        self.sent.append({"kind": kind, **json.loads(text)})


class KnowledgeGraphPage:
    """The Bookshop served by the cdd server's toolsets, as the Knowledge Graph app's server reaches it, with its session
    open, the story map active in markdown and drawio, the Discovery and Specification stages shown, and the story map
    read once, as a page shows it before an edit."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {SESSION: json.dumps({"name": SESSION_NAME}), **FILES}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        server = ProjectToolsets(project=self.root)
        server.start([ToolsetReference.parsed(text) for text in (*TOOLSETS, *SERVED_BESIDE)])
        self._host = McpHost(server)
        self.chat = _ChatSentTo()
        self.refused = ""
        self.answer: dict = {}
        self.paths: dict[tuple[str, ...], str] = {}
        self._chat_reached = patch("space.session.session_graph.Chat.load", return_value=self.chat)
        self._chat_reached.start()
        self.answered("sessions.switch", name=SESSION_NAME, create=True)
        for format in ("markdown", "drawio"):
            self.answered("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity="story_map", format=format, is_chosen=True)
        # The panes show the story map's and the scenarios' stages, chosen on the guidance panel's stage chips: a session
        # nobody chose stages for shows only the stage its ticket stands in, Discovery for the new shop, with no scenarios.
        for stage, alone in SHOWN_STAGES:
            self.answered("session.toggle_guidance", session=SESSION_NAME, part="stage", name=stage, alone=alone)
        self.story_editor()
        self.tree()

    def keep_story_tests_in(self, *languages: str) -> None:
        """Choose each language for the session's story tests, as the guidance panel's format toggle does, so an edit
        writes every story test of the shop in it."""
        for language in languages:
            self.answered("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity="acceptance_tests", format=language, is_chosen=True)

    def leave(self) -> None:
        self._chat_reached.stop()

    def answered(self, tool: str, **arguments: object):
        """What the cdd server answers tool for the chat as a view calls it, its writes after the answer made."""
        call = ToolCall(arguments, self.root, ToolRequest(ChatPointer(CHAT), tool, self._host, answers_a_chat=True, from_a_view=True))
        answer = self._host.answer_for_chat(call, None)
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return json.loads(json.dumps(answer, default=data_of))

    def edited(self, tool: str, read_path: str, file: str = MAP, **arguments: object):
        """An edit an entry of the tree makes through its node's generated client, and the tree read again after it, as
        the app reads it once the edit answers; the seconds both took. A refusal is kept (refused), as the page shows it.
        """
        started = time.perf_counter()
        try:
            self.answer = self.answered(tool, file=file, read_path=read_path, **arguments)
        except Exception as refused:  # noqa: BLE001 - the page shows any refusal (failures.failWith), so the steps read it
            self.refused = f"{type(refused).__name__}: {refused}"
        self.shown = self.tree()
        self.seconds = time.perf_counter() - started
        return self.answer

    def tree(self) -> list[tuple[str, ...]]:
        """Every entry of the Stories tree the Knowledge Graph app draws of the story map and the scenarios file, each
        opened, by the names from its root down to it, in the order drawn."""
        return self.tree_of("stories", MAP, SCENARIOS)

    def tree_of(self, practice: str, *paths: str) -> list[tuple[str, ...]]:
        """Every entry of practice's tree the Knowledge Graph app draws of the files at paths, each opened, by the names
        from its root down to it, in the order drawn; the path its tools name each by is kept (path_of)."""
        node_filter = {"practices": [practice]}
        trees = self.answered("session.graph_trees", session=SESSION_NAME, paths=list(paths), node_filter=node_filter)["trees"]
        shown, closed = [], [(entry, ()) for entry in trees]
        while closed:
            entry, above = closed.pop(0)
            if entry["children_left_out"]:
                entry = self.answered("session.graph_branch", session=SESSION_NAME, node_id=entry["node"]["node_id"], paths=list(paths), node_filter=node_filter)
            named = (*above, entry["node"]["name"])
            shown.append(named)
            self.paths[named] = entry["node"]["path"]
            closed[0:0] = [(child, named) for child in entry["children"]]
        return shown

    def path_of(self, *named: str) -> str:
        """The path the tools name the entry drawn last under the names named by, from its root down, as the page keeps
        it for the node pressed (PressedNode.node.path)."""
        return next(path for names, path in self.paths.items() if names[-len(named):] == named)

    def under(self, name: str, shown: list[tuple[str, ...]] | None = None) -> list[str]:
        """The names of the entries the tree, read after the last edit or as shown, draws right under the entry called
        name."""
        return [each[-1] for each in (self.shown if shown is None else shown) if len(each) > 1 and each[-2] == name]

    def names(self) -> list[str]:
        """The name of every entry the tree, read after the last edit, draws."""
        return [shown[-1] for shown in self.shown]

    def story_editor(self) -> str:
        """What the Story Editor reads of the story map, as it reads it every two seconds."""
        return json.dumps(self.answered("story-map.show", file=MAP))

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def edited_by_hand(self, file: str, old: str, new: str) -> None:
        """file with old replaced by new, as another editor saves it."""
        (self.root / file).write_text(self.text(file).replace(old, new), encoding="utf-8")

# Epic: Edit Nodes In Practice Windows
# Orders: 0.9.3.1

# Story: Edit Node In Practice Explorer
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | The base edits every node of every practice shares, made on the node's entry in a pane's hierarchy: rename in place, move before a sibling, move under another parent, and remove.
# |
# | ### Domain terms
# |
# | - [model node](../../../harness/graph/.context/graph-model.md#modelnode--node): the base edits every practice node shares: rename, change a field, delete, move before, add under.
# | - [pane](../../../harness/panes/.context/panes-model.md#pane): one UI under the guidance panel, such as the Knowledge Graph Explorer or the Story Editor; every pane reads its trees again when the session changes.
# | - change log: the record each base edit is appended to before the node changes and writes its own lines in every format the session keeps active ([change-log-persistence-model.md](../../../harness/graph/.context/change-log-persistence-model.md)).
# | - hand edit: a change made to a format's file outside the node tools, found when the node's write is refused because the file changed since its text was kept.
# |
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/main-sketch.md`, NodeGraphView | the tree's structural edits on each entry: rename in place, remove (`node.delete`), drag (`node.moveBefore`), drop (`parent.addUnder`); the domain operation only, nothing kept in the page; every pane reads again on `Session.after` |
# | | `.context/main-sketch.md`, ModelNode (generic node editor) | the base edits stay: rename, change field, delete, move before, add under; every UI edit goes through these and the practice's tools, never a file write |
# | | The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
# | | The person, 2026-12-09 (single node edit) | one node edit is appended to the change log and shows in the view the person used within one second; every other format is written after the answer |
# | | `harness/graph/.context/change-log-persistence-model.md`, HandEdit, FailedWrite | a write refused because the file changed by hand is sent to the chat as a hand edit; a write that fails in one format is told to the chat with the change, format, file and error |
# | | `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |
with story("Edit Node In Practice Explorer"):
    with scenario("A node renamed in place is renamed in every pane and format"):
        with given("the Knowledge Graph Explorer and the Story Editor show the epic *Sell Books* of a story map the size of this repository's"):
            self.page = KnowledgeGraphPage()
            self.page.shown = self.page.tree()
            expect(("Sell Books" in self.page.names(), "Sell Books" in self.page.story_editor())).to(equal((True, True)))
        with when("the Person opens *Sell Books* in the Node Editor with the ✎ on its entry in the Knowledge Graph Explorer, and renames it to *Sell Books Online* there"):
            # epic = graph.node(SelectionPath(stories, Sell Books))
            # epic.rename("Sell Books Online")
            #   -> changeLog.append(rename)
            self.page.edited("epic.rename", EPIC, name="Sell Books Online")
        with then("the Knowledge Graph Explorer shows the epic *Sell Books Online* within one second of the rename"):
            expect(("Sell Books Online" in self.page.names(), "Sell Books" in self.page.names())).to(equal((True, False)))
            expect(self.page.seconds).to(be_below(SHOWN_WITHIN_SECONDS))
        with and_("the Story Editor shows *Sell Books Online*"):
            expect(self.page.story_editor()).to(contain("Sell Books Online"))
        with and_("the story map and its drawing hold *Sell Books Online* in place of *Sell Books* once they are written after the answer"):
            expect(("# (E) Sell Books Online" in self.page.text(MAP), "Sell Books Online" in self.page.text(DRAWIO))).to(equal((True, True)))
            expect(self.page.text(MAP)).not_to(contain("# (E) Sell Books\n"))
            self.page.leave()
    with scenario("A node dragged before a sibling moves there"):
        with given("the sub-epic *Fill Cart* holds the stories *Add Book To Cart* then *Change Quantity*"):
            self.page = KnowledgeGraphPage()
            self.page.shown = self.page.tree()
            expect(self.page.under("Fill Cart")[:2]).to(equal(["Add Book To Cart", "Change Quantity"]))
        with when("the Person drags *Change Quantity* before *Add Book To Cart* in the Knowledge Graph Explorer"):
            # story = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Change Quantity))
            # sibling = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Add Book To Cart))
            # story.move_before(sibling)
            self.page.edited("story.move_before", OTHER_STORY, other={"file": MAP, "read_path": STORY})
        with then("every pane lists *Change Quantity* first under *Fill Cart*"):
            expect(self.page.under("Fill Cart")[:2]).to(equal(["Change Quantity", "Add Book To Cart"]))
            editor = self.page.story_editor()
            expect(editor.index("Change Quantity")).to(be_below(editor.index("Add Book To Cart")))
        with and_("the story map holds *Change Quantity* before *Add Book To Cart*"):
            expect(self.page.text(MAP).index("Change Quantity")).to(be_below(self.page.text(MAP).index("Add Book To Cart")))
            self.page.leave()
    with scenario("A node dropped on another parent moves under it"):
        with given("the sub-epics *Fill Cart* and *Check Out*, with *Change Quantity* under *Fill Cart*"):
            self.page = KnowledgeGraphPage()
            self.page.shown = self.page.tree()
            expect(("Change Quantity" in self.page.under("Fill Cart"), "Change Quantity" in self.page.under("Check Out"))).to(equal((True, False)))
        with when("the Person drops *Change Quantity* on *Check Out* in the Knowledge Graph Explorer"):
            # story = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Change Quantity))
            # parent = graph.node(SelectionPath(stories, Sell Books, Check Out))
            # story.add_under(parent)
            #   -> graph.batch([story.move_under]) -> EditAnswered.changed(story at its new path)
            self.moved = self.page.answered("graph.batch", edits=[{"tool": "story.move_under", "arguments": {"file": MAP, "read_path": OTHER_STORY, "parent": {"file": MAP, "read_path": CHECK_OUT}}}])
            # What the panes and the story map show once the drop answers, before the rename that follows it.
            self.dropped, self.dropped_map = self.page.tree(), self.page.text(MAP)
        with then("every pane shows *Change Quantity* under *Check Out*"):
            expect(self.page.under("Check Out", self.dropped)).to(contain("Change Quantity"))
            check_out = self.dropped_map.split("## (E) Check Out")[1].split("## (E)")[0]
            expect(check_out).to(contain("Change Quantity"))
        with but_("not under *Fill Cart*"):
            expect(self.page.under("Fill Cart", self.dropped)).not_to(contain("Change Quantity"))
            fill_cart = self.dropped_map.split("## (E) Fill Cart")[1].split("## (E)")[0]
            expect(fill_cart).not_to(contain("Change Quantity"))
        with when("the Person then renames *Change Quantity* to *Adjust Quantity* in the Node Editor"):
            # story = the node the move answered, at the path it has under Check Out (EditAnswered.changed)
            # graph.batch([story.rename("Adjust Quantity")])
            moved = self.moved["edits"][0]["changed"][0]["entry"]["node"]
            started = time.perf_counter()
            self.answer = self.page.answered("graph.batch", edits=[{"tool": "story.rename", "arguments": {"file": moved["file_named_by_tools"], "read_path": moved["path"], "name": "Adjust Quantity"}}])
            self.page.shown = self.page.tree()
            self.page.seconds = time.perf_counter() - started
        with then("the Knowledge Graph Explorer shows *Adjust Quantity* under *Check Out* within one second of the rename"):
            renamed = self.answer["edits"][0]["changed"][0]["entry"]["node"]
            expect((self.answer["failed"], renamed["name"], renamed["path"].startswith(f"{CHECK_OUT}/"))).to(equal((False, "Adjust Quantity", True)))
            expect(self.page.under("Check Out")).to(contain("Adjust Quantity"))
            expect(self.page.seconds).to(be_below(SHOWN_WITHIN_SECONDS))
        with and_("the story map holds *Adjust Quantity* under *Check Out*, with no *Change Quantity* left anywhere"):
            check_out = self.page.text(MAP).split("## (E) Check Out")[1].split("## (E)")[0]
            expect(("Adjust Quantity" in check_out, "Change Quantity" in self.page.text(MAP), "Change Quantity" in self.page.names())).to(equal((True, False, False)))
            self.page.leave()
    with scenario("A node removed goes with every node under it"):
        with given("the story *Add Book To Cart* holds the scenario *Add one book* with its steps, in its scenarios file and in its story tests in Python, TypeScript and JavaScript, the languages the session keeps them in"):
            self.page = KnowledgeGraphPage()
            self.page.keep_story_tests_in(*STORY_TEST_LANGUAGES)
            self.page.shown = self.page.tree()
            expect(self.page.under("Add one book")[:3]).to(equal(ONE_BOOK_STEPS))
        with when("the Person removes *Add one book* from its entry in the Knowledge Graph Explorer"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # scenario.delete()
            self.page.edited("scenario.remove", ONE_BOOK, file=SCENARIOS)
        with then("no pane shows *Add one book* or its steps"):
            expect([name for name in ("Add one book", *ONE_BOOK_STEPS[1:]) if name in self.page.names()]).to(equal([]))
        with and_("the scenarios file of *Add Book To Cart* no longer holds them"):
            expect(("Scenario: Add one book" in self.page.text(SCENARIOS), "the Customer adds Tiny Tales" in self.page.text(SCENARIOS))).to(equal((False, False)))
            self.page.leave()
    with scenario("An edit to a file changed by hand since it was read goes to the chat as a hand edit"):
        with given("the story map was changed by hand since the graph kept its text"):
            self.page = KnowledgeGraphPage()
            self.page.edited_by_hand(MAP, "# (E) Sell Books\n", "# (E) Sell Used Books\n")
        with when("the Person renames the epic *Sell Books* to *Sell Books Online* in the Knowledge Graph Explorer"):
            # epic = graph.node(SelectionPath(stories, Sell Books))
            # epic.rename("Sell Books Online")
            #   -> NodeLines.write refused: FileChangedOutside -> WriteFailuresTold.hand_edit(HandEdit(story-map.md, markdown, difference))
            self.page.edited("epic.rename", EPIC, name="Sell Books Online")
        with then("the chat that opened the session is told of the hand edit to the story map, with its difference from the kept text"):
            told = [each for each in self.page.chat.sent if Path(MAP).name in each["failure"]]
            expect([(each["kind"], "changed by hand" in each["failure"], "+# (E) Sell Used Books" in each["context"]) for each in told]).to(equal([("failure", True, True)]))
        with but_("the story map keeps the hand edit, not overwritten by the rename"):
            expect(("# (E) Sell Used Books" in self.page.text(MAP), "Sell Books Online" in self.page.text(MAP))).to(equal((True, False)))
            self.page.leave()
    with scenario("A write that fails in one format is told to the chat"):
        with given("the session keeps the story map active in markdown and drawio"):
            self.page = KnowledgeGraphPage()
        with but_("the story map's drawio file cannot be written"):
            self.refused = writes_refused(self.page.root / DRAWIO)
            self.refused.__enter__()
        with when("the Person renames the epic *Sell Books* to *Sell Books Online* in the Knowledge Graph Explorer"):
            # epic = graph.node(SelectionPath(stories, Sell Books))
            # epic.rename("Sell Books Online")
            #   -> drawio write fails -> WriteFailuresTold.failed(FailedWrite(rename, drawio, story-map.drawio, error))
            self.page.edited("epic.rename", EPIC, name="Sell Books Online")
            self.refused.__exit__(None, None, None)
        with then("the chat is told the rename, the drawio format, the file and the error"):
            told = [each["failure"] for each in self.page.chat.sent if Path(DRAWIO).name in each["failure"]]
            expect([("rename on sell-books" in said, said.startswith("drawio could not write"), str(self.page.root / DRAWIO) in said, "No space left on device" in said) for said in told]).to(equal([(True, True, True, True)]))
        with and_("the panes and the story map's markdown show *Sell Books Online*"):
            expect(("Sell Books Online" in self.page.names(), "# (E) Sell Books Online" in self.page.text(MAP))).to(equal((True, True)))
            self.page.leave()
    # The page's side, the entry above read again and put in place with the open rows kept open, is proven in
    # knowledge-graph-pane.test.tsx ("should take away a scenario a chat removed"); here the call the pane holds open.
    with scenario("A node a chat removes leaves an open Knowledge Graph at once"):
        with given("the Knowledge Graph Explorer shows the story *Add Book To Cart* open, with its scenario *Add one book*"):
            self.page = KnowledgeGraphPage()
            # Kept in every language, as the removal above keeps them: with none chosen, the trees still showed the
            # scenario after the removal though its file no longer held it (told to the lead on card ba34e08d0c61).
            self.page.keep_story_tests_in(*STORY_TEST_LANGUAGES)
            self.page.shown = self.page.tree()
            self.position = self.page.answered("session.graph_changes_after", session=SESSION_NAME, position=-1)["position"]
            expect(self.page.under("Add Book To Cart")).to(contain("Add one book"))
        with when("a chat removes *Add one book* with its node tool"):
            started = time.perf_counter()
            self.page.answered("scenario.remove", file=SCENARIOS, read_path=ONE_BOOK)
            self.changes = self.page.answered("session.graph_changes_after", session=SESSION_NAME, position=self.position)
            self.page.shown = self.page.tree()
            self.seconds = time.perf_counter() - started
        with then("the Knowledge Graph Explorer no longer shows *Add one book* within one second, and *Add Book To Cart* stays open"):
            expect((self.changes["changed"], "Add one book" in self.page.under("Add Book To Cart"), self.seconds < SHOWN_WITHIN_SECONDS)).to(equal(([{"practice": "stories", "path": ONE_BOOK, "path_after": None}], False, True)))
            self.page.leave()
    # The page's side, what the answer told drawn under Saved, is proven in knowledge-graph-pane.test.tsx ("should say
    # beside Saved what a remove left in the code"); here the remove as the tree sends it, through graph.batch, and what
    # its answer tells (EditAnswered.told) (card 087f5bcfa356).
    with scenario("A node removed that a story test still holds says why it stays"):
        with given("the story *Add Book To Cart* holds the scenario *Add one book* in its scenarios file and in its story tests in Python, TypeScript and JavaScript"):
            self.page = KnowledgeGraphPage()
            expect(["Add one book" in self.page.text(file) for file in (SCENARIOS, PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([True, True, True, True]))
        with but_("the session keeps its story tests in Python alone"):
            self.page.keep_story_tests_in("python")
        with when("the Person removes *Add one book* from its entry in the Knowledge Graph Explorer"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # graph.batch([scenario.remove])
            #   -> EditAnswered.told(code_left)
            self.answer = self.page.answered("graph.batch", edits=[{"tool": "scenario.remove", "arguments": {"file": SCENARIOS, "read_path": ONE_BOOK}}])
        with then("the scenarios file and the Python story test of *Add Book To Cart* no longer hold *Add one book*"):
            expect(["Add one book" in self.page.text(file) for file in (SCENARIOS, PYTHON)]).to(equal([False, False]))
        with and_("the Knowledge Graph Explorer says Saved with the TypeScript and JavaScript story tests that still hold *Add one book* under it"):
            told = "\n".join(self.answer["edits"][0]["told"].get("code_left", []))
            expect([file in told for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([False, True, True]))
            self.page.leave()
    # The page's side, the Node Editor and every pane's marks letting the removed node and the nodes under it go, by the
    # path each was pressed with, once graph.batch answers, is proven in node-graph-view.test.tsx ("should tell the
    # node removed") and chosen-nodes.test.tsx ("with a node removed while nodes under it are chosen"); here the remove
    # as the tree sends it, and the paths the page clears by.
    with scenario("A node removed leaves the Node Editor and the marks of every pane"):
        with given("the Knowledge Graph Explorer shows the scenario *Add one book* of the story *Add Book To Cart*, with its steps"):
            self.page = KnowledgeGraphPage()
            self.page.keep_story_tests_in(*STORY_TEST_LANGUAGES)
            self.page.shown = self.page.tree()
            expect(self.page.under("Add one book")[:3]).to(equal(ONE_BOOK_STEPS))
        with and_("the Node Editor edits the first step of *Add one book*"):
            self.edited = self.page.path_of("Add one book", ONE_BOOK_STEPS[0])
        with and_("the File Explorer's graph list marks *Add one book* and its first step, which the Content Viewer is still reading"):
            self.marked = [self.page.path_of("Add one book"), self.edited]
            expect([path.startswith(f"{ONE_BOOK}/") for path in self.marked]).to(equal([False, True]))
        with when("the Person removes *Add one book* from its entry in the Knowledge Graph Explorer"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # graph.batch([scenario.remove])
            #   -> ChosenNodes.nodeRemoved(scenario)
            self.answer = self.page.answered("graph.batch", edits=[{"tool": "scenario.remove", "arguments": {"file": SCENARIOS, "read_path": ONE_BOOK}}])
        with then("the Node Editor edits no node and asks for one to be chosen"):
            expect((self.answer["failed"], self.answer["edits"][0]["refusal"])).to(equal((False, "")))
        with and_("no pane marks or shows *Add one book* or any of its steps"):
            self.page.shown = self.page.tree()
            expect([name for name in ("Add one book", *ONE_BOOK_STEPS[1:]) if name in self.page.names()]).to(equal([]))
            self.page.leave()
    # The page's side, the class drawn back where it was and the Node Editor still editing it, is proven in
    # node-graph-view.test.tsx ("should tell nothing of a remove the graph refused"); here the refusal graph.batch answers.
    with scenario("A remove the graph refuses leaves the node in the Node Editor"):
        with given("the domain model holds the aggregate *Cart*, whose only root, the class *Cart*, holds other classes"):
            self.page = KnowledgeGraphPage()
            self.page.shown = self.page.tree_of("ddd", MODEL)
            expect(self.page.under("Cart")).to(contain("CartLine"))
        with and_("the Node Editor edits the class *Cart*"):
            self.edited = self.page.path_of("Cart", "Cart")
            expect(self.edited).to(equal(CART))
        with when("the Person removes the class *Cart* from its entry in the Knowledge Graph Explorer"):
            # cart = graph.node(SelectionPath(ddd, Ordering, Cart, Cart))
            # graph.batch([cart.remove])
            #   -> AggregateParts.let_go refused: AggregateRuleBroken
            self.answer = self.page.answered("graph.batch", edits=[{"tool": "domain-class.remove", "arguments": {"file": MODEL, "read_path": CART}}])
        with then("the Knowledge Graph Explorer shows *Cart* where it was and says why the graph refused to remove it"):
            said = self.answer["edits"][0]["refusal"] or self.answer["edits"][0]["failure"]
            self.page.shown = self.page.tree_of("ddd", MODEL)
            expect((self.answer["failed"], "is the only root of" in said, self.page.path_of("Cart", "Cart"))).to(equal((True, True, CART)))
        with and_("the Node Editor still edits the class *Cart*"):
            expect(self.page.under("Cart")).to(equal(["Cart", "CartLine"]))
            self.page.leave()
    with scenario("A node of any practice is renamed in the Node Editor through its practice's client"):
        # examples: screen, aggregate, class, context, background, step
        # outline-examples: {"screen": {"example": "screen", "practice": "UX", "kind": "screen", "node": "Cart", "renamed": "Shopping Cart", "tool": "screen"}, "aggregate": {"example": "aggregate", "practice": "DDD", "kind": "aggregate", "node": "Cart", "renamed": "Basket", "tool": "aggregate"}, "class": {"example": "class", "practice": "Clean Engineering", "kind": "class", "node": "Shelf", "renamed": "Bookshelf", "tool": "ooad-class"}, "context": {"example": "context", "practice": "BDD", "kind": "context", "node": "with an empty cart", "renamed": "with no books in the cart", "tool": "context"}, "background": {"example": "background", "practice": "Stories", "kind": "background", "node": "A full cart", "renamed": "A cart of two books", "tool": "background"}, "step": {"example": "step", "practice": "Stories", "kind": "Then step", "node": "the cart holds one book", "renamed": "the cart holds a single book", "tool": "step"}}
        with given("the Knowledge Graph Explorer shows the <kind> *<node>* of the <practice> practice"):
            # The Knowledge Graph registers each practice's node types with their generated client and view
            # (practice-node-views.ts, proven drawn and renamed in node-graph-view.test.tsx); here the installer writes them.
            self.written = _practice_node_adapters()
        with when("the Person opens *<node>* in the Node Editor and renames it to *<renamed>*"):
            # client = XClientGenerated.named(api, node.file_named_by_tools, node.path); client.rename(renamed)
            self.clients = {row: self.written[f"{folder}/{slug}.ts"] for row, (folder, slug, _, _, _) in PRACTICE_NODES.items()}
            self.views = {row: self.written[f"{folder}/{slug}-views.tsx"] for row, (folder, slug, _, _, _) in PRACTICE_NODES.items()}
        with then("the Node Editor draws *<node>* with the <practice> practice's generated view and renames it through its generated client, which calls <tool>.rename"):
            for row, (_, slug, kind, tool, held_as) in PRACTICE_NODES.items():
                # NodeGraphViews.of finds the view by the type the graph holds the node as, so the kind registers it.
                expect(re.search(r"nodeTypes: \[([^\]]*)\]", self.views[row]).group(1)).to(contain(f"'{held_as}'"))
                expect(self.clients[row]).to(contain(f"static named(api: CddApi, file: string, readPath: string): {kind}ClientGenerated {{"))
                expect(self.clients[row]).to(contain("rename(name: string): Promise<"))
                expect(self.clients[row]).to(contain(f"('{tool}.rename', {{ file: this.#file, read_path: this.#readPath, name }})"))
                expect(self.views[row]).to(contain(f"export function {kind}ViewGenerated("))
    with scenario("A node's name double-clicked in a pane is renamed there"):
        # examples: knowledge graph, file explorer, content viewer
        # outline-examples: {"knowledge graph": {"example": "knowledge graph", "pane": "Knowledge Graph Explorer"}, "file explorer": {"example": "file explorer", "pane": "File Explorer"}, "content viewer": {"example": "content viewer", "pane": "Content Viewer"}}
        with given("the <pane> shows the epic *Sell Books*"):
            raise NotImplementedError
        with when("the Person double-clicks the name *Sell Books* in the <pane>"):
            raise NotImplementedError
        with then("an edit box holding *Sell Books* takes the name's place in the <pane>"):
            raise NotImplementedError
        with when("the Person types *Sell Books Online* in it and presses Enter"):
            raise NotImplementedError
        with then("the <pane> shows *Sell Books Online* at once, saying Saving until the graph answers and Saved once it has"):
            raise NotImplementedError
        with and_("the story map holds *Sell Books Online* in place of *Sell Books*"):
            raise NotImplementedError
    with scenario("Escape in a name's edit box leaves the name as it was"):
        with given("the Knowledge Graph Explorer shows the epic *Sell Books* with an edit box open on its name"):
            raise NotImplementedError
        with when("the Person types *Sell Books Online* in it and presses Escape"):
            raise NotImplementedError
        with then("the Knowledge Graph Explorer shows the name *Sell Books* again, with no edit box"):
            raise NotImplementedError
        with and_("no rename reaches the graph, so the story map still holds *Sell Books*"):
            raise NotImplementedError
    with scenario("A rename made in a name's edit box that the graph refuses says why beside the name"):
        with given("the story map holds the stories *Add Book To Cart* and *Gift Wrap A Book*, and the Knowledge Graph Explorer shows an edit box open on the name *Gift Wrap A Book*"):
            raise NotImplementedError
        with when("the Person types *Add Book To Cart* in it and presses Enter"):
            raise NotImplementedError
        with then("the Knowledge Graph Explorer shows *Gift Wrap A Book* again and says beside it that the rename is refused because another story on the map is called *Add Book To Cart*"):
            raise NotImplementedError
        with and_("the story map keeps *Gift Wrap A Book*"):
            raise NotImplementedError
    with scenario("An epic a chat adds at the top of the story map keeps an open Knowledge Graph as it was"):
        with given("the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open, scrolled down to *Add one book*"):
            raise NotImplementedError
        with when("a chat adds the epic *Return Books* at the top of the story map with its node tool"):
            raise NotImplementedError
        with then("*Return Books* shows under the story map within a second, read again from the story map's root alone, while *Sell Books* and *Add Book To Cart* stay open and the tree stays where it was scrolled"):
            raise NotImplementedError
    with scenario("An entry the graph no longer holds is read again from the entry above it"):
        with given("the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open"):
            raise NotImplementedError
        with when("a chat edits *Add Book To Cart*, and another chat removes it before the Knowledge Graph reads it again"):
            raise NotImplementedError
        with then("*Sell Books* is read again in its place, without *Add Book To Cart*, and stays open, and no other entry of the tree closes"):
            raise NotImplementedError
    with scenario("A change log that went back keeps an open Knowledge Graph as it was"):
        with given("the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open"):
            raise NotImplementedError
        with when("the session's change log answers a position before the one the Knowledge Graph followed, as after the cdd server started again, or a position past it that names no node"):
            raise NotImplementedError
        with then("the root of each practice the tree shows is read again in its place, while *Sell Books* and *Add Book To Cart* stay open and the tree stays where it was scrolled"):
            raise NotImplementedError
        with but_("the trees are not read whole, which closed every open entry"):
            raise NotImplementedError
    with scenario("An entry whose read again fails is read again at the next edit"):
        with given("the Knowledge Graph Explorer shows the story *Add Book To Cart* open, with its scenario *Add one book*"):
            raise NotImplementedError
        with when("a chat renames *Add one book* to *Add a single book*, and the Knowledge Graph's read of *Add Book To Cart* again fails"):
            raise NotImplementedError
        with then("the guidance panel's error icon turns red, its hover card saying why the read failed, and the tree still shows *Add Book To Cart* as it was, without reading the trees whole"):
            raise NotImplementedError
        with and_("at the next edit any chat makes, *Add Book To Cart* is read again with the entries that edit names, and shows *Add a single book*"):
            raise NotImplementedError
    with scenario("Two entries the graph no longer holds read the entry above them once"):
        with given("the Knowledge Graph Explorer shows the sub-epic *Fill Cart* open, with its stories *Add Book To Cart* and *Change Quantity* open"):
            raise NotImplementedError
        with when("a chat edits both stories, and another chat removes both before the Knowledge Graph reads them again"):
            raise NotImplementedError
        with then("*Fill Cart* is read again once, in their place, without either story, and stays open"):
            raise NotImplementedError
