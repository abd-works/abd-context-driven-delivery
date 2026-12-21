"""A graph opened by names first (``GraphReads.open_names``): the first read holds the names a person looks for, epics
down to stories, modules, bounded contexts, aggregates and screens, from the few files that write them, and says of
every other file that it is not read yet."""

import json
import threading
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

from expects import be, be_empty, be_false, be_none, be_true, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph, PracticeRuleRun
from harness.graph.graph_build import BuildStep, GraphBuild
from harness.graph.graph_reads import GraphReads
from harness.graph.links_owed import LinksOwed
from harness.graph.practice_reading import PracticeReading
from harness.graph.rules_not_run import RulesNotRun
from cdd_guidance.practices.performance.graph_overlay import PerformanceOverlay
from cdd_guidance.practices.stories.model.graph_reading import StoriesReading
from cdd_guidance.practices.tdd.graph_overlay import TddOverlay
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FILES = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book To Cart\n### (S) Shopper --> Empty Cart\n",
    ".context/bounded-context-map.md": "# Bookshop\n\n## Ordering\n\nTakes orders.\n\n### Cart\n\nKeeps what a shopper buys.\n",
    "story_tests/sell-books/fill-cart/add_book_to_cart_story.test.md": (
        "# Add Book To Cart\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n"
    ),
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    "shop/cart.py": "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "shop/cart_spec.py": "from mamba import description, it\n\nwith description('a cart'):\n    with it('holds one book'):\n        pass\n",
    ".context/ux/ux.json": json.dumps({"name": "Bookshop", "screens": [{"name": "Cart Page"}]}),
}
BOOK_STORY = "story_tests/sell-books/fill-cart/add_book_to_cart_story.test.md"
SHOP_MODEL = "shop/.context/shop-model.md"
# The shop with a model document carding its Cart, and code of the module besides that declares another class.
MODELLED_SHOP = {
    SHOP_MODEL: "# Shop\n\n## Cart\n\nWhat a shopper buys.\n\n------\n----\n+ add(title: str): None\n",
    "shop/ledger.py": "class Ledger:\n    def record(self, title: str) -> None:\n        self.title = title\n",
}


class OpenedBookshop:
    """A bookshop of one file of each kind, and more files when given, in a folder of its own, and a graph of every
    practice opened on it by names."""

    def __init__(self, more: dict[str, str] | None = None) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for path, text in {**FILES, **(more or {})}.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        self.graph = Graph(PRACTICE_CATALOGUE.create_all())
        self.graph.reads.open_names(self.root)

    def names(self, practice: str, *types: str) -> list[str]:
        """The name of each node of types the graph holds of practice, sorted."""
        nodes = self.graph.practices.named(practice).reading.in_graph
        return sorted(node.name for kind in types for node in nodes.nodes(kind))

    def _node(self, practice: str, node_type: str, name: str):
        return next(node for node in self.graph.practices.named(practice).reading.in_graph.nodes(node_type) if node.name == name)

    def opened(self, practice: str, node_type: str, name: str) -> None:
        """Open the node of node_type called name, as a view showing what it holds does."""
        self.graph.reads.open_node(practice, self._node(practice, node_type, name))

    def not_read_yet(self, practice: str, node_type: str, name: str) -> bool:
        return self.graph.practices.named(practice).reading.not_read_yet(self._node(practice, node_type, name))

    def removed(self) -> None:
        self._folder.cleanup()


with description("a graph opened by names first") as self:
    with before.all:
        self.shop = OpenedBookshop()

    with after.all:
        self.shop.removed()

    with it("should hold each epic, sub-epic and story of the story map"):
        expect(self.shop.names("stories", "Epic", "SubEpic", "Story")).to(equal(["Add Book To Cart", "Empty Cart", "Fill Cart", "Sell Books"]))

    with it("should hold each module"):
        expect(self.shop.names("clean_engineering", "Module")).to(contain("shop"))

    with it("should hold each bounded context and aggregate"):
        expect(self.shop.names("ddd", "BoundedContext", "Aggregate")).to(equal(["Cart", "Ordering"]))

    with it("should hold each screen"):
        expect(self.shop.names("ux", "Screen")).to(equal(["Cart Page"]))

    with it("should hold no scenario, class or spec"):
        held = [*self.shop.names("stories", "Scenario", "Step"), *self.shop.names("clean_engineering", "OoadClass", "Operation"), *self.shop.names("bdd", "Observation")]
        expect(held).to(be_empty)

    with it("should say a file that only opening a node reads is not read yet"):
        expect(self.shop.graph.reads.has_read(BOOK_STORY)).to(be_false)

    with it("should say the story whose scenarios it has not read is not read yet"):
        expect(self.shop.not_read_yet("stories", "Story", "Add Book To Cart")).to(be_true)

    with it("should say the story map is read"):
        expect(self.shop.graph.reads.has_read(".context/story-map.md")).to(be_true)


with description("a node opened on a graph opened by names") as self:
    with before.all:
        self.shop = OpenedBookshop()

    with after.all:
        self.shop.removed()

    with context("that is a story") as self:
        with before.all:
            self.shop.opened("stories", "Story", "Add Book To Cart")

        with it("should hold the story's scenarios"):
            expect(self.shop.names("stories", "Scenario")).to(equal(["Add one book"]))

        with it("should be read"):
            expect(self.shop.not_read_yet("stories", "Story", "Add Book To Cart")).to(be_false)

        with it("should leave the code not read yet"):
            expect(self.shop.graph.reads.has_read("shop/cart.py")).to(be_false)

    # An edit names its node by path, and writes the story's scenarios file too, so it opens what lies below every node
    # on that path first; a step's path is held only once its story's scenarios file is read.
    with context("that an edit names by the path of a step not read yet") as self:
        with before.all:
            self.edited = OpenedBookshop()
            self.edited.graph.reads.open_path("stories", "sell-books/fill-cart/add-book-to-cart/add-one-book/step-1")

        with after.all:
            self.edited.removed()

        with it("should hold the story's scenarios"):
            expect(self.edited.names("stories", "Scenario")).to(equal(["Add one book"]))

    # Card 4a59321f0013: an edit's load, its writes before the answer and its drawing after it each opened the path of a
    # screen again, and each walked the story folders of every story it links, seconds a time on this repository.
    with context("that an edit names by a path whose files were read, the graph holding the same files since") as self:
        with before.all:
            self.edited = OpenedBookshop()
            path = "sell-books/fill-cart/add-book-to-cart/add-one-book/step-1"
            self.edited.graph.reads.open_path("stories", path)
            self.worked_out = []
            toward = GraphReads.files_toward
            with patch.object(GraphReads, "files_toward", lambda reads, *named: self.worked_out.append(named) or toward(reads, *named)):
                self.edited.graph.reads.open_path("stories", path)

        with after.all:
            self.edited.removed()

        with it("should not work out the files toward the path again"):
            expect(self.worked_out).to(be_empty)

    with context("that is a module") as self:
        with before.all:
            self.shop.opened("clean_engineering", "Module", "shop")

        with it("should hold the module's classes"):
            expect(self.shop.names("clean_engineering", "OoadClass")).to(contain("Cart"))

        with it("should hold the members of its classes"):
            expect(self.shop.names("clean_engineering", "Operation")).to(contain("add"))

        with it("should hold what its specs observe"):
            expect(self.shop.names("bdd", "Observation")).to(equal(["holds one book"]))

    # An edit of a class card names the model document and the class's path, which its code gives it, so it reads the
    # code that declares the class and joins the card to it, and never every file of the module above it: that read
    # every file of harness/graph, 256 files, 25 to 78 s, for each edit of graph-populate-model.md (card 9eb5fa46b8a1).
    with context("that an edit of its module's model document names by the path of a class") as self:
        with before.all:
            self.modelled = OpenedBookshop(MODELLED_SHOP)
            self.modelled.graph.reads.open_files([self.modelled.root / SHOP_MODEL])
            self.modelled.graph.reads.open_path("clean_engineering", "shop/cart")

        with after.all:
            self.modelled.removed()

        with it("should read the code that declares the class"):
            expect(self.modelled.graph.reads.has_read("shop/cart.py")).to(be_true)

        with it("should hold the class its card describes once, at the path its code gives it"):
            nodes = self.modelled.graph.practices.named("clean_engineering").reading.in_graph.nodes_at_path("shop/cart")
            expect([node.source.file for node in nodes if node.type == "OoadClass"]).to(equal(["shop/cart.py"]))

        with it("should leave the module's other code not read yet"):
            expect(self.modelled.graph.reads.has_read("shop/ledger.py")).to(be_false)


# Card 1a9077e4d971: the files a view lists were chosen before the graph was made current, and a graph just given other
# overlays has no manifest, so each counted as read and the view held no class.
with description("a graph opened by names given other overlays") as self:
    with before.all:
        self.shop = OpenedBookshop()
        self.shop.graph.overlays = ["lern_domain_driven"]
        self.shop.graph.reads.current(files=[self.shop.root / "shop/cart.py"])
        self.listed = self.shop.names("clean_engineering", "OoadClass")
        self.shop.graph.set_overlays([])

    with after.all:
        self.shop.removed()

    with it("should hold the class of a file a view lists next"):
        expect(self.listed).to(equal(["Cart"]))

    with it("should hold names alone again when the overlays are applied at once"):
        expect((self.shop.names("stories", "Story"), self.shop.names("clean_engineering", "OoadClass"))).to(equal((["Add Book To Cart", "Empty Cart"], [])))


# A graph of named files read for a chat's call, as DDD's domain model and BDD's specs read theirs (card baf9af6cecfc).
with description("a graph of named files read for a chat's call") as self:
    with before.all:
        self.shop = OpenedBookshop()
        graph = Graph(PRACTICE_CATALOGUE.create_all())
        chat = ToolCall(request=ToolRequest(answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(chat):
            graph.load_files(str(self.shop.root), ["clean_engineering"], ["shop/cart.py"], call=chat)
        self.classes = [node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")]

    with after.all:
        self.shop.removed()

    with it("should hold what they declare"):
        expect(self.classes).to(contain("Cart"))


class PracticesRead:
    """The key of each practice whose reading reads, in order, while a block runs."""

    def __init__(self) -> None:
        self.keys: list[str] = []
        self._read = PracticeReading.read

    @contextmanager
    def counted(self) -> Iterator[None]:
        with patch.object(PracticeReading, "read", side_effect=lambda reading: self.keys.append(reading.practice.key) or self._read(reading), autospec=True):
            yield


# Card 68a06042552d (issue #238): an edit that opened a file the graph had not read read again, before it answered, every
# practice that reads after the file's own, to link them to what the file holds: a code file read DDD, Stories, UX and
# BDD again, 1.9 s on this repository's graph, 4.8 s once a session had opened 352 files, and a story test read DDD and
# UX. The lead's choice: only the practices that may read the file read it before the edit answers, and every other
# practice's links are made after the answer.
def owed_while_drawn(graph: Graph, practices: list[str]) -> bool:
    """Whether the graph owes links while the formats of nodes of practices are written after an edit's answer, as
    the drawing thread writes them holding the Change Log's turn (*WritesAfterAnswer*)."""
    stack = ExitStack()
    stack.enter_context(graph.changes.taking_turns)
    stack.enter_context(graph.reads.unchanging_after_answer(practices))
    try:
        return graph.build.links_owed.owed
    finally:
        stack.close()


def steps_of_batch(graph: Graph, practices: list[str], edits: int) -> list[BuildStep]:
    """The step of each build made while a batch of edits of nodes of practices is made, holding the Change Log's turn
    as a batch does (*NodeBatch*), each edit in its own ``unchanging`` block."""
    steps: list[BuildStep] = []
    run = GraphBuild.run
    stack = ExitStack()
    stack.enter_context(patch.object(GraphBuild, "run", side_effect=lambda build, task, state=None: steps.append(task.step) or run(build, task, state), autospec=True))
    stack.enter_context(graph.changes.taking_turns)
    reads = graph.reads
    try:
        for _ in range(edits):
            with reads.unchanging(practices):
                pass
    finally:
        stack.close()
    return steps


class LinksBuildFailed(Exception):
    """The build making the owed links failed, as a read that meets a file it cannot parse does."""


def edited_with_links_failing(graph: Graph, practices: list[str]) -> bool:
    """Edit a node of practices while every build making owed links fails; whether the edit failed for it."""

    def fails(build, task, state=None) -> None:
        if task.step is BuildStep.LINK:
            raise LinksBuildFailed()
        run(build, task, state)

    run = GraphBuild.run
    reads = graph.reads
    with patch.object(GraphBuild, "run", side_effect=fails, autospec=True):
        try:
            with reads.unchanging(practices):
                return False
        except LinksBuildFailed:
            return True


with description("a file a chat's edit opens on a graph opened by names") as self:
    with context("that is code") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                self.before_answer = list(self.read.keys)
                self.shop.graph.build.links_owed.wait_until_made()

        with after.all:
            self.shop.removed()

        with it("should read only Clean Engineering before the edit answers"):
            expect(self.before_answer).to(equal(["clean_engineering"]))

        with it("should hold the file's classes when the edit answers"):
            expect(self.shop.names("clean_engineering", "OoadClass")).to(contain("Cart"))

        with it("should read every practice that links to the code after the edit answers"):
            expect(self.read.keys[len(self.before_answer):]).to(contain("ddd", "stories", "ux"))

    # Card 204fa5da6bd6, the review of 68a06042552d: a call naming DDD right after the edit's answer, before the thread
    # making the owed links ran, saw DDD without its links to the code, so a node tool following a link could fail or
    # edit the wrong node.
    with context("that is code, then made current for a call naming DDD before the owed links are made") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with patch.object(LinksOwed, "starts_thread", return_value=False):
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                        self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                        self.owed_before = self.shop.graph.build.links_owed.owed
                        self.scope_before = self.shop.graph.scope
                        self.before_call = len(self.read.keys)
                        self.shop.graph.reads.current(["ddd"])

        with after.all:
            self.shop.removed()

        with it("should owe DDD its links once the edit answers"):
            expect(self.owed_before).to(be_true)

        with it("should read DDD again for the call before it answers"):
            expect(self.read.keys[self.before_call:]).to(contain("ddd"))

        with it("should owe no practice its links when the call answers"):
            expect(self.shop.graph.build.links_owed.owed).to(be_false)

        with it("should leave the graph's scope as the edit left it"):
            expect(self.shop.graph.scope).to(be(self.scope_before))

    # Card bdf717056bba: a story map shown while the rules were counted over every file made, on its own call, the
    # links each file the count read left owed, reading Stories and BDD again, 3 s and 2.8 s of one show; the map shows
    # epics, stories and their own files, none of the links a read of code leaves owed.
    with context("that is code, then made current to show the nodes of Stories before the owed links are made") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with patch.object(LinksOwed, "starts_thread", return_value=False):
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                        self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                        self.before_call = len(self.read.keys)
                        self.shop.graph.reads.current(["stories"], linked=False)

        with after.all:
            self.shop.removed()

        with it("should read no practice for the show"):
            expect(self.read.keys[self.before_call:]).to(be_empty)

        with it("should still owe Stories its links when the show answers"):
            expect(self.shop.graph.build.links_owed.owes_any({"stories"})).to(be_true)

    with context("that is code, then a node of DDD edited before the owed links are made") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with patch.object(LinksOwed, "starts_thread", return_value=False):
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                        self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                        self.before_edit = len(self.read.keys)
                        reads = self.shop.graph.reads
                        with reads.unchanging(["ddd"]):
                            self.owed_in_edit = self.shop.graph.build.links_owed.owed

        with after.all:
            self.shop.removed()

        with it("should owe no practice its links while the edit is made"):
            expect(self.owed_in_edit).to(be_false)

        with it("should read DDD again before the edit is made"):
            expect(self.read.keys[self.before_edit:]).to(contain("ddd"))

    with context("that is code, then a node of Clean Engineering edited before the owed links are made") as self:
        with before.all:
            self.shop = OpenedBookshop()
            with patch.object(LinksOwed, "starts_thread", return_value=False):
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                    reads = self.shop.graph.reads
                    with reads.unchanging(["clean_engineering"]):
                        self.owed_in_edit = self.shop.graph.build.links_owed.owed

        with after.all:
            self.shop.removed()

        # Clean Engineering reads before every practice that owes, so its edit waits for none of their links.
        with it("should still owe the practices that read after it their links while the edit is made"):
            expect(self.owed_in_edit).to(be_true)

    # Card 9eb5fa46b8a1: an observation.rename on a spec file, after another edit had opened it, made DDD's, Stories' and
    # UX's owed links first, since BDD reads after them; on the server that read walked every folder of the repository
    # for DDD, over 30 s beside other calls. BDD's own read made BDD's links, so its edit owes none of theirs.
    with context("that is code with its spec, then a node of BDD edited before the owed links are made") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with patch.object(LinksOwed, "starts_thread", return_value=False):
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                        self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py", self.shop.root / "shop" / "cart_spec.py"])
                        self.read_by_open = list(self.read.keys)
                        reads = self.shop.graph.reads
                        with reads.unchanging(["bdd"]):
                            self.owed_in_edit = self.shop.graph.build.links_owed.owed

        with after.all:
            self.shop.removed()

        with it("should read BDD for the spec when it is opened"):
            expect(self.read_by_open).to(contain("bdd"))

        with it("should read no practice that owes its links before the edit is made"):
            expect(self.read.keys[len(self.read_by_open):]).to(be_empty)

        with it("should still owe the practices BDD reads after their links while the edit is made"):
            expect(self.owed_in_edit).to(be_true)

    # The review of 44d0f8eac: links made inside the Change Log's turn kept every other edit waiting for the build.
    with context("that is code, then a node of DDD edited before the owed links are made, as the turn is taken") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.turn_held_while_linked: list[bool] = []
            graph = self.shop.graph
            made = GraphReads._owed_links_made
            with patch.object(LinksOwed, "starts_thread", return_value=False):
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                    with patch.object(GraphReads, "_owed_links_made", side_effect=lambda reads: self.turn_held_while_linked.append(graph.changes.holds_turn) or made(reads), autospec=True):
                        reads = graph.reads
                        with reads.unchanging(["ddd"]):
                            self.owed_in_edit = graph.build.links_owed.owed

        with after.all:
            self.shop.removed()

        with it("should make the owed links before the edit takes the Change Log's turn"):
            expect(self.turn_held_while_linked).to(equal([False]))

        with it("should owe no practice its links while the edit is made"):
            expect(self.owed_in_edit).to(be_false)

    # The drawing thread writes after an edit's answer holding the Change Log's turn; its node was edited already, so it
    # makes no links, which would keep every edit behind it waiting for the build.
    with context("that is code, then the formats of a node of DDD written after the edit's answer") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with patch.object(LinksOwed, "starts_thread", return_value=False):
                    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                        self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                        self.before_write = len(self.read.keys)
                        self.owed_in_write = owed_while_drawn(self.shop.graph, ["ddd"])

        with after.all:
            self.shop.removed()

        with it("should read no practice while the formats are written"):
            expect(self.read.keys[self.before_write:]).to(be_empty)

        with it("should still owe DDD its links while the formats are written"):
            expect(self.owed_in_write).to(be_true)

    # The review of 44d0f8eac: each edit of a batch may build the owed links again.
    with context("that is code, then five nodes of DDD edited in one batch before the owed links are made"):
        with before.all:
            self.shop = OpenedBookshop()
            graph = self.shop.graph
            with patch.object(LinksOwed, "starts_thread", return_value=False):
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                    self.steps = steps_of_batch(graph, ["ddd"], 5)

        with after.all:
            self.shop.removed()

        with it("should make the owed links once, not once for each edit"):
            expect([step for step in self.steps if step is BuildStep.LINK]).to(equal([BuildStep.LINK]))

    # The review of 44d0f8eac: a build making the owed links that fails must not leave the graph on the scope it built.
    with context("that is code, then a node of DDD edited while the build making the owed links fails"):
        with before.all:
            self.shop = OpenedBookshop()
            graph = self.shop.graph
            with patch.object(LinksOwed, "starts_thread", return_value=False):
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    graph.reads.open_files([self.shop.root / "shop" / "cart.py"])
                    self.scope_before = graph.scope
                    edited_with_links_failing(graph, ["ddd"])

        with after.all:
            self.shop.removed()

        with it("should put the graph's scope back as the edit's read left it"):
            expect(self.shop.graph.scope).to(be(self.scope_before))

        with it("should leave the graph stale, so the next read reads it whole"):
            expect(self.shop.graph.reads.stale_because).not_to(be_none)

    with context("that is a story's scenarios") as self:
        with before.all:
            self.shop = OpenedBookshop()
            self.read = read = PracticesRead()
            with read.counted():
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
                    self.shop.graph.reads.open_path("stories", "sell-books/fill-cart/add-book-to-cart/add-one-book")
                self.before_answer = list(self.read.keys)
                self.shop.graph.build.links_owed.wait_until_made()

        with after.all:
            self.shop.removed()

        with it("should read no practice that only links to Stories before the edit answers"):
            expect(self.before_answer).not_to(contain("ux"))

        with it("should hold the story's scenarios when the edit answers"):
            expect(self.shop.names("stories", "Scenario")).to(equal(["Add one book"]))

        with it("should read UX's links after the edit answers"):
            expect(self.read.keys[len(self.before_answer):]).to(contain("ux"))


with description("a file opened on a graph opened by names for no chat's call") as self:
    with before.all:
        self.shop = OpenedBookshop()
        self.read = read = PracticesRead()
        with read.counted():
            self.shop.graph.reads.open_files([self.shop.root / "shop" / "cart.py"])

    with after.all:
        self.shop.removed()

    # A spec or a command waits for its own read, so its next read finds every practice linked to the file.
    with it("should read every practice that links to the code before it returns"):
        expect(self.read.keys).to(contain("clean_engineering", "ddd", "stories", "ux"))

    with it("should owe no practice its links"):
        expect(self.shop.graph.build.links_owed.owed).to(be_false)


class StepsHeldForAnEdit:
    """The steps a check's rules take, each supplement overlay's read and each practice's rules in turn, the first of
    them held until a call waits for the graph's reads; what ran, in order: each step, named for its overlay or its
    practice, and the edit."""

    def __init__(self, graph: Graph) -> None:
        self.happened: list[str] = []
        self.started = threading.Event()
        self._graph = graph
        self._check = PracticeRuleRun.check
        self._overlay_reads = {TddOverlay: TddOverlay.read, PerformanceOverlay: PerformanceOverlay.read}

    @contextmanager
    def held(self) -> Iterator[None]:
        with ExitStack() as stack:
            stack.enter_context(patch.object(PracticeRuleRun, "check", side_effect=self._checked, autospec=True))
            for overlay in self._overlay_reads:
                stack.enter_context(patch.object(overlay, "read", side_effect=self._overlay_read, autospec=True))
            yield

    def _overlay_read(self, overlay, graph: Graph) -> None:
        self._held_first()
        self._overlay_reads[type(overlay)](overlay, graph)
        self.happened.append(f"overlay {type(overlay).__name__}")

    def _checked(self, run: PracticeRuleRun, *given) -> None:
        self._held_first()
        self._check(run, *given)
        self.happened.append("rules")

    def _held_first(self) -> None:
        if self.started.is_set():
            return
        self.started.set()
        waits_until = time.monotonic() + 5
        while not self._graph.reads.changing.waiters and time.monotonic() < waits_until:
            time.sleep(0.005)


# The person, 2026-12-20: no give-way. The check after an edit reads its file and runs its rules in one build, holding
# the graph's reads until it ends, which takes under a second on this repository's graph; an edit arriving meanwhile
# waits for it.
with description("an after-edit check on a graph opened by names") as self:
    with context("that runs its rules while an edit waits for the graph"):
        with before.all:
            self.shop = OpenedBookshop()
            graph = self.shop.graph
            self.checked = self.shop.root / "checked.json"
            self.rules = rules = StepsHeldForAnEdit(graph)
            with rules.held():
                check = threading.Thread(target=graph.reads.refreshed, args=(["shop/cart.py"], self.checked), kwargs={"joins": True}, daemon=True)
                check.start()
                rules.started.wait(5)
                reads = graph.reads
                with reads.unchanging(["clean_engineering"]):
                    rules.happened.append("edit")
                check.join(10)
            in_graph = graph.practices.named("clean_engineering").reading.in_graph
            self.cart_nodes = {node.node_id for node in in_graph.nodes() if node.source_file is not None and Path(node.source_file).name == "cart.py"}
            self.not_run = RulesNotRun(in_graph.root).nodes

        with after.all:
            self.shop.removed()

        with it("should make the edit once the check has run all its rules"):
            expect(self.rules.happened[-1]).to(equal("edit"))

        with it("should still run the rules of every node read from the file it checks"):
            expect(self.cart_nodes & self.not_run).to(be_empty)

        with it("should write the nodes of the file it checks at the check's file"):
            expect(self.checked.is_file()).to(be_true)


# Card 556ebd3823f5: making the graph current read again a file a node tool named that had changed on disk, so a node
# renamed by hand was looked for at its old path in the person's text and refused, where the edit should take the hand
# edit as it writes and tell the chat. A tool that finds no node at its path reads the file then
# (changed_by_hand_spec, card 33c0429ed024).
with description("a file a node tool names, changed on disk by no tool after its practice was checked") as self:
    with before.all:
        self.shop = OpenedBookshop()
        graph = self.shop.graph
        graph.reads.current(["stories"])
        story_map = self.shop.root / ".context" / "story-map.md"
        story_map.write_text(FILES[".context/story-map.md"].replace("Sell Books", "Sell Used Books"), encoding="utf-8")
        self.read = read = PracticesRead()
        with read.counted():
            graph.reads.current(["stories"], [story_map])

    with after.all:
        self.shop.removed()

    with it("should hold the file as the graph read it, for the edit to take the hand edit as it writes"):
        expect(self.shop.names("stories", "Epic")).to(equal(["Sell Books"]))


with description("a file a node tool names, unchanged since its practice was checked") as self:
    with before.all:
        self.shop = OpenedBookshop()
        graph = self.shop.graph
        graph.reads.current(["stories"])
        self.read = read = PracticesRead()
        with read.counted():
            graph.reads.current(["stories"], [self.shop.root / ".context" / "story-map.md"])

    with after.all:
        self.shop.removed()

    with it("should read no practice again"):
        expect(self.read.keys).to(be_empty)


# Card d28752e68380: every edit reads its file again, which gives the graph a new manifest, and UX asks of each story a
# link leads into whether it is not read yet; each answer listed the story's folders again, 0.7 s of a 1 s edit.
with description("a story asked whether it is not read yet, after an edit read a file the graph keeps again") as self:
    with before.all:
        self.shop = OpenedBookshop()
        self.shop.not_read_yet("stories", "Story", "Empty Cart")
        graph = self.shop.graph
        graph.manifest = graph.manifest.read_again([self.shop.root / ".context" / "story-map.md"])
        self.listed: list[object] = []
        behind = StoriesReading.files_behind
        with patch.object(StoriesReading, "files_behind", side_effect=lambda reading, node: self.listed.append(node) or behind(reading, node), autospec=True):
            self.answer = self.shop.not_read_yet("stories", "Story", "Empty Cart")

    with after.all:
        self.shop.removed()

    with it("should list no folder of the story again"):
        expect(self.listed).to(be_empty)

    with it("should still answer that the story is not read yet"):
        expect(self.answer).to(be_true)
