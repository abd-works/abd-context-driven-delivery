"""A node a node tool renames or moves, with every node under it, has every link that reaches one of them from another
node lead to it at its new path, in the same edit, whatever practice holds the link and whichever practice's node it is
(the person, 2026-12-15: "every crud; move, rename etc needs to work like above", "EVERY SCHEMA, DON'T BE SPECIFIC TO
UX"). Each link is led there by its holder's own relink edit, the one way removal takes links out (*LinksToRemoved*).
Before card 553fc9c6c837 only the Stories practice followed links to a node it renamed or moved, and a DDD class or a
Clean Engineering class renamed or moved left links in other files naming its old path."""

import json
import logging
import re
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.graph_reads import GraphReads
from harness.graph.links_reaching import ReachingLink
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.actions.render.render import Render  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import DETAILS, LIST, ShopProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE as SHOP_MAP  # noqa: E402
from harness.graph.node_links import LinkNotHeld  # noqa: E402
from harness.graph.persistent_node import PersistentNode  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_UX = "cdd_guidance.practices.ux.model.nodes"
_DDD = "cdd_guidance.practices.ddd.model"
_CODE = "cdd_guidance.practices.clean_engineering.model.base_class_model"
_TOOLSETS = (
    f"{_UX}:Screen",
    f"{_DDD}.building_blocks:DomainClass",
    f"{_DDD}.nodes:Aggregate",
    f"{_DDD}.nodes:BoundedContext",
    f"{_CODE}:OoadClass",
)
_SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
_UX_FILE = "ux/ux.json"
_MODEL = ".context/domain-model.md"
_STORY = "sell-books/fill-cart/add-book-to-cart"
_ADD_ONE = f"{_STORY}/add-one-book"
_CART_LINE = "[CartLine](../../../.context/domain-model.md#cartline-value-object)"
_TERM_LINE = "[CartLine](../.context/domain-model.md#cartline-value-object)"
_CODE_MODEL = "tools/.context/tools-model.md"
_OTHER_MODEL = "other/.context/other-model.md"
_SPEC = "tools/queue_spec.py"
# The module card of tools, whose prose links the headings of two classes of its model document.
_CODE_CARD = "tools/.context/module-context.md"
_QUEUE_LINE = "[Queue](tools-model.md#queue)"
_ANSWER_LINE = "[GivenAnswer](tools-model.md#givenanswer--queue)"
_MAP_DRAWING = ".context/story-map.drawio"
# The session's idea file, which names the stories its ticket covers by a `Story:` link to each.
_IDEA = f"#### Story: [Add Book To Cart](#{_STORY})\n\n#### Story: [Pay For Cart](#sell-books/pay/pay-for-cart)\n"
_FILES = {
    MAP_FILE: "# (E) Sell Books\n## (E) Fill Cart\n### (S) Customer --> Add Book To Cart\n## (E) Pay\n### (S) Customer --> Pay For Cart\n",
    _MODEL: """# Domain Model

## Ordering | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
+ << composition >> lines: CartLine[]

#### CartLine <<Value Object>>

------
+ quantity: int

### Order

#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId
""",
    _SCENARIOS: (
        "# Sub-epic: Fill Cart\n\n## Story: Add Book To Cart\n\n"
        f"### Scenario: Add one book\n\n*Given* an empty cart\n*When* the Customer adds a book\n*Then* the cart holds one {_CART_LINE}\n"
    ),
    _UX_FILE: json.dumps({"name": "shop", "screens": [{
        "type": "Screen", "name": "Cart", "slug": "cart",
        "shows": [f"[Add Book To Cart](#{_STORY})"],
        "shows_scenarios": [f"[Add Book To Cart › Add one book](#{_ADD_ONE})"],
        "domain_terms": [_TERM_LINE], "regions": [],
    }]}, indent=2),
    _CODE_CARD: f"# tools\n\nEach chat keeps a {_QUEUE_LINE}, and each answer waits as a {_ANSWER_LINE}.\n",
    _CODE_MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n## GivenAnswer : Queue\n\nAn answer waiting to be sent.\n\n"
                 "------\n+ << composition >> queue: Queue\n",
    "other/.context/module-context.md": "# other\n",
    _OTHER_MODEL: "# other\n\n## Shelf\n\nWhere books wait.\n",
    "tools/queue.py": "class Queue:\n    pass\n",
    _SPEC: (
        "from mamba import description, it\n\n\n"
        'with description("a queue"):\n    # aligns with: [Queue](#tools/queue)\n\n'
        f'    with it("should hold one book"):\n        # specifies: [Add Book To Cart › Add one book](#{_ADD_ONE})\n        pass\n'
    ),
}


_PUT_ONE = "sell-books/fill-cart/put-book-in-cart/add-one-book"
# _FILES with an interaction of the Cart screen carrying out the scenario's When→Then pair, each step by its path.
_PAIRED = {**_FILES, _UX_FILE: json.dumps({"name": "shop", "screens": [{
    "type": "Screen", "name": "Cart", "slug": "cart",
    "shows": [f"[Add Book To Cart](#{_STORY})"], "regions": [],
    "interactions": [{"type": "Interaction", "name": "add a book", "pair": {
        "when": f"[Add Book To Cart › Add one book › the Customer adds a book](#{_ADD_ONE}/step-2)",
        "thens": [f"[Add Book To Cart › Add one book › the cart holds one CartLine](#{_ADD_ONE}/step-3)"]}}],
}]}, indent=2)}


# _FILES with the Cart screen showing Pay For Cart too, whose scenarios file nothing opened before the rename, and that a
# load of the screen as its tools load it reads (``UxGraphReading.files_toward``): leading the screen's links on writes
# none of it.
_PAY_SCENARIOS = "story_tests/sell-books/pay/pay_story.test.md"
_SHOWS_PAY = {**_FILES, _PAY_SCENARIOS: (
    "# Sub-epic: Pay\n\n## Story: Pay For Cart\n\n"
    "### Scenario: Pay by card\n\n*Given* a cart\n*When* the Customer pays\n*Then* the order is placed\n"
), _UX_FILE: json.dumps({"name": "shop", "screens": [{
    "type": "Screen", "name": "Cart", "slug": "cart",
    "shows": [f"[Add Book To Cart](#{_STORY})", "[Pay For Cart](#sell-books/pay/pay-for-cart)"],
    "shows_scenarios": [f"[Add Book To Cart › Add one book](#{_ADD_ONE})"],
    "domain_terms": [_TERM_LINE], "regions": [],
}]}, indent=2)}


# _SHOWS_PAY with files under the top epic's folder that nothing opened before its rename: a story test writing the epic's
# heading (``Epic.code_shapes``), a browser story test naming nothing of it, and a note naming it only in prose. Only
# the files that write its heading or a link to a path under it need reading before the rename; the folder's move takes
# the others to the new folder as they are.
_EPIC_STORY_TEST = "story_tests/sell-books/fill-cart/fill_cart_story.test.py"
_NAMES_NOTHING = "story_tests/sell-books/fill-cart/add-book-to-cart/add-book-to-cart.story.ui_e2e_spec.py"
_PROSE = "story_tests/sell-books/pay/pay-notes.md"
_UNOPENED_EPIC = {
    **_SHOWS_PAY,
    _EPIC_STORY_TEST: (
        "from story_test import given, scenario, story, then, when\n\n# Epic: Sell Books\n# Sub-epic: Fill Cart\n\n"
        'with story("Add Book To Cart"):\n    with scenario("Add one book"):\n        with given("an empty cart"):\n            pass\n'
    ),
    _NAMES_NOTHING: "def test_adds_a_book(page):\n    page.goto('/cart')\n",
    _PROSE: "Notes: Sell Books takes cards first.\n",
}


def _paths_linked(text: str) -> list[str]:
    """The path each link of text names, in its order."""
    return re.findall(r"\]\(#([^)]*)\)", text)


def _project(edit: str, **arguments) -> BoardsProject:
    """A project of _FILES, whose session's idea file links both stories (_IDEA), whose chat made edit with arguments."""
    project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
    _idea_file(project).write("Fill carts faster", _IDEA)
    project.call_from_chat(edit, **arguments)
    return project


class _WritesFailed(logging.Handler):
    """What the graph logged as failed while it was held: a write after an edit's answer, which no caller is left to catch."""

    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage() + (f": {record.exc_info[1]!r}" if record.exc_info else ""))

    def __enter__(self) -> "_WritesFailed":
        logging.getLogger("harness.graph").addHandler(self)
        return self

    def __exit__(self, *_exc) -> None:
        logging.getLogger("harness.graph").removeHandler(self)


def _idea_file(project: BoardsProject):
    """The idea file of the session project's chat works in."""
    return ToolCall({}, project.root).session.idea_file


def _named_by_step(project: BoardsProject) -> list[str]:
    """The path of each class the scenario's step links, as the session's graph holds it."""
    stories = ToolCall({}, project.root).session.session_graph.graph.practices.opened["stories"]
    in_graph = stories.reading.in_graph
    step = next(node for node in in_graph.nodes() if node.path.startswith(_ADD_ONE + "/") and "CartLine" in node.name)
    return [edge.child.path for edge in in_graph.edge_index.from_parent("names", step)]


with description("a node a node tool renames or moves, another file linking it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with description("a Stories story a UX screen and a BDD it link, renamed"):
        with before.all:
            loaded: list[str] = []
            holder_named_by_tools = ReachingLink.holder_named_by_tools

            def counted(reaching: ReachingLink, call: ToolCall, graph) -> PersistentNode:
                loaded.append(reaching.kind.__name__)
                return holder_named_by_tools(reaching, call, graph)

            spans_rendered = PersistentNode._spans_rendered

            def rendered(node: PersistentNode, format: str, place, edits: list, logged: bool = False) -> bool:
                loaded.append(f"rendered {type(node).__name__}")
                return spans_rendered(node, format, place, edits, logged)

            with patch.object(ReachingLink, "holder_named_by_tools", counted), patch.object(PersistentNode, "_spans_rendered", rendered):
                self.project = _project("story.rename", file=MAP_FILE, read_path=_STORY, name="Put Book In Cart")
            self.ux = self.project.text_of(_UX_FILE)
            self.screens_loaded = loaded.count("Screen")
            self.screens_rendered = loaded.count("rendered JsonScreen")

        with it("should lead the screen's links to the story and its scenario to their new paths"):
            expect(_paths_linked(self.ux)).to(equal(["sell-books/fill-cart/put-book-in-cart", "sell-books/fill-cart/put-book-in-cart/add-one-book"]))

        # Card c03d9fe96bb4: an epic rename loaded the Guidance page's screen again for each of its 79 links to the
        # epic's stories, each load working out the files of its 260 links again: 11 s of the rename under cProfile.
        with it("should load the screen once for both of its links"):
            expect(self.screens_loaded).to(equal(1))

        # The same rename read and rendered the screen's record of 260 links again for each relink: 8 s under cProfile.
        with it("should write the screen's record once for both of its links"):
            expect(self.screens_rendered).to(equal(1))

        with it("should give the screen's link to the scenario the story's new name"):
            expect(json.loads(self.ux)["screens"][0]["shows_scenarios"]).to(equal(["[Put Book In Cart › Add one book](#sell-books/fill-cart/put-book-in-cart/add-one-book)"]))

        with it("should lead the BDD it's link to the scenario to its new path"):
            expect(_paths_linked(self.project.text_of(_SPEC))).to(contain("sell-books/fill-cart/put-book-in-cart/add-one-book"))

        with it("should lead the session's idea file's Story link to the story's new path"):
            expect(_idea_file(self.project).story_paths).to(equal(["sell-books/fill-cart/put-book-in-cart", "sell-books/pay/pay-for-cart"]))

    with context("a Stories story a UX screen and a BDD it link, renamed, the screen showing a story nobody opened"):
        with before.all:
            opening = []
            read_again: list[list[str]] = []
            open_files = GraphReads.open_files
            refresh = GraphReads.refresh

            def opened(reads: GraphReads, files: list[Path]) -> None:
                opening.append(True)
                try:
                    open_files(reads, files)
                finally:
                    opening.pop()

            def refreshed(reads: GraphReads, paths: list[str], checks: bool = True):
                if opening:
                    read_again.append(sorted(Path(path).name for path in paths))
                return refresh(reads, paths, checks)

            project = BoardsProject(_SHOWS_PAY, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            with patch.object(GraphReads, "open_files", opened), patch.object(GraphReads, "refresh", refreshed):
                project.call_from_chat("story.rename", file=MAP_FILE, read_path=_STORY, name="Put Book In Cart")
            self.project = project
            self.read_again = read_again

        # Card c03d9fe96bb4: an epic rename of 79 stories loaded the Guidance page's screen to lead its links on, reading
        # the story files of every story the screen links, 22 files and 2.6 s, though the relinks wrote none of them.
        with it("should read only the files linking the story, not the stories the screen links"):
            expect(self.read_again).to(equal([["queue_spec.py"]]))

        with it("should lead the screen's links to the story's new path"):
            expect(_paths_linked(self.project.text_of(_UX_FILE))).to(equal(["sell-books/fill-cart/put-book-in-cart", "sell-books/pay/pay-for-cart", "sell-books/fill-cart/put-book-in-cart/add-one-book"]))

    # Card d0a4d2f67de2: the first rename of an epic read the files linking it, then, in a read of its own, the files of
    # its folder nobody had opened, each read reading the practices again: 1.5 s and 5.6 s of a 16 s rename.
    with context("a Stories sub-epic whose folder nobody opened, a UX screen and a BDD it linking its story, renamed"):
        with before.all:
            opening = []
            read_again: list[list[str]] = []
            open_files = GraphReads.open_files
            refresh = GraphReads.refresh

            def opened(reads: GraphReads, files: list[Path]) -> None:
                opening.append(True)
                try:
                    open_files(reads, files)
                finally:
                    opening.pop()

            def refreshed(reads: GraphReads, paths: list[str], checks: bool = True):
                if opening:
                    read_again.append(sorted(Path(path).name for path in paths))
                return refresh(reads, paths, checks)

            project = BoardsProject(_SHOWS_PAY, shown_first=_PAY_SCENARIOS, toolsets=_TOOLSETS)
            with patch.object(GraphReads, "open_files", opened), patch.object(GraphReads, "refresh", refreshed):
                project.call_from_chat("epic.rename", file=MAP_FILE, read_path="sell-books/fill-cart", name="Load Cart")
            self.project = project
            self.read_again = read_again

        with it("should read its folder's files in the read of the files linking it"):
            expect(self.read_again).to(equal([["fill_cart_story.test.md", "queue_spec.py"]]))

        with it("should lead the BDD it's link to the story's scenario to its new path"):
            expect(self.project.text_of(_SPEC)).to(contain("#sell-books/load-cart/add-book-to-cart/add-one-book)"))

    with context("a Stories top epic whose folder nobody opened, renamed: a story test writing its heading, one naming nothing, a note naming it in prose"):
        with before.all:
            opening = []
            read_again: list[list[str]] = []
            open_files = GraphReads.open_files
            refresh = GraphReads.refresh

            def opened(reads: GraphReads, files: list[Path]) -> None:
                opening.append(True)
                try:
                    open_files(reads, files)
                finally:
                    opening.pop()

            def refreshed(reads: GraphReads, paths: list[str], checks: bool = True):
                if opening:
                    read_again.append(sorted(Path(path).name for path in paths))
                return refresh(reads, paths, checks)

            project = BoardsProject(_UNOPENED_EPIC, shown_first=_PAY_SCENARIOS, toolsets=_TOOLSETS)
            with patch.object(GraphReads, "open_files", opened), patch.object(GraphReads, "refresh", refreshed):
                project.call_from_chat("epic.rename", file=MAP_FILE, read_path="sell-books", name="Sell Novels")
            self.project = project
            self.read_again = read_again

        with it("should read only the files that write its heading or link a path under it, not one naming nothing nor one naming it in prose"):
            expect(self.read_again).to(equal([["fill_cart_story.test.md", "fill_cart_story.test.py", "queue_spec.py"]]))

        with it("should lead the BDD it's link, which names a path under it and not its name, to the new path"):
            expect(self.project.text_of(_SPEC)).to(contain("#sell-novels/fill-cart/add-book-to-cart/add-one-book)"))

        with it("should write its new name at the story test's heading"):
            expect(self.project.text_of(_EPIC_STORY_TEST.replace("sell-books", "sell-novels"))).to(contain("# Epic: Sell Novels\n"))

        with it("should move the files it did not read, as they were"):
            moved = {file: self.project.text_of(file.replace("sell-books", "sell-novels")) for file in (_NAMES_NOTHING, _PROSE)}
            expect(moved).to(equal({file: _UNOPENED_EPIC[file] for file in (_NAMES_NOTHING, _PROSE)}))

    with context("a Stories story only the session's idea file links, renamed"):
        with before.all:
            self.project = _project("story.rename", file=MAP_FILE, read_path="sell-books/pay/pay-for-cart", name="Pay For Order")

        with it("should lead the idea file's Story link to the story's new path"):
            expect(_idea_file(self.project).story_paths).to(equal([_STORY, "sell-books/pay/pay-for-order"]))

    with context("a Stories story a UX screen and a BDD it link, renamed in a batch of edits"):
        with before.all:
            self.project = _project("graph.batch", edits=[
                {"tool": "story.rename", "arguments": {"file": MAP_FILE, "read_path": _STORY, "name": "Put Book In Cart"}},
                {"tool": "story.edit_description", "arguments": {"file": MAP_FILE, "read_path": "sell-books/pay/pay-for-cart", "description": "The Customer pays."}},
            ])
            self.changes = [(change.operation, change.node_path, change.arguments.get("old", "")) for change in self.project.changes]

        with it("should lead the screen's links to the story's new path"):
            expect(_paths_linked(self.project.text_of(_UX_FILE))).to(equal(["sell-books/fill-cart/put-book-in-cart", "sell-books/fill-cart/put-book-in-cart/add-one-book"]))

        with it("should keep each relink once, after the rename and before the next edit"):
            relinks = self.changes[1:-1]
            expect(([self.changes[0][0], self.changes[-1][0]], {each[0] for each in relinks}, len(set(relinks)), len(relinks))).to(equal((["rename", "edit_description"], {"relink"}, 3, 3)))

    with context("a Stories story a UX screen and a BDD it link, renamed, its last relink refused"):
        with before.all:
            relinked = PersistentNode.relinked
            made = []

            def refused_last(node, relation, old, new):
                made.append(relation)
                if len(made) == 3:
                    raise LinkNotHeld(node, relation, old)
                return relinked(node, relation, old, new)

            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            _idea_file(self.project).write("Fill carts faster", _IDEA)
            # The story map is drawn in draw.io too, which a rename writes once its last relink is made.
            Render().for_call(ToolCall({}, self.project.root)).render("stories-story-map", format="drawio", paths=[MAP_FILE], source="markdown")
            ToolCall({}, self.project.root).session.graph.active_formats = ["markdown", "drawio"]
            self.drawn = self.project.text_of(_MAP_DRAWING)
            PersistentNode.relinked = refused_last
            try:
                self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=_STORY, name="Put Book In Cart")
            except LinkNotHeld as refused:
                self.refused = refused
            finally:
                PersistentNode.relinked = relinked
            self.relinks_made = len(made)

        with it("should refuse the rename with the relink's refusal, after the relinks before it"):
            expect((type(self.refused), self.relinks_made)).to(equal((LinkNotHeld, 3)))

        with it("should put back every file the rename and its relinks wrote"):
            expect({file: self.project.text_of(file) for file in (MAP_FILE, _UX_FILE, _SPEC, _SCENARIOS)}).to(equal({file: _FILES[file] for file in (MAP_FILE, _UX_FILE, _SPEC, _SCENARIOS)}))

        with it("should leave the story map's drawing as it was before the rename"):
            expect((self.project.text_of(_MAP_DRAWING), "Add Book To Cart" in self.drawn)).to(equal((self.drawn, True)))

        with it("should leave the idea file's Story link at the story's old path"):
            expect(_idea_file(self.project).story_paths).to(equal([_STORY, "sell-books/pay/pay-for-cart"]))

        with it("should keep no change of the rename or its relinks in the log"):
            expect([change.operation for change in self.project.changes]).to(be_empty)

    with context("a Stories story a UX interaction pairs two steps of, renamed, the UX map's relinks replayed from the log"):
        with before.all:
            renamed = BoardsProject(_PAIRED, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            renamed.call_from_chat("story.rename", file=MAP_FILE, read_path=_STORY, name="Put Book In Cart")
            self.relinks = [change for change in renamed.changes if change.operation == "relink"]
            written = {**renamed.sources, _UX_FILE: _PAIRED[_UX_FILE]}
            # The UX map's own file never took the relinks, as a write that failed leaves it: every other format passed.
            self.project = BoardsProject(written, changes=renamed.changes, python_passed=renamed.changes[-1].position, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.waiting = self.project.synch()
            self.ux = json.loads(self.project.text_of(_UX_FILE))["screens"][0]

        with it("should lead the interaction's When and Then links to the story's new path"):
            expect(_paths_linked(json.dumps(self.ux["interactions"]))).to(equal([f"{_PUT_ONE}/step-2", f"{_PUT_ONE}/step-3"]))

        with it("should leave no format waiting after the synch"):
            expect(self.waiting).to(be_empty)

    with description("a Stories story a UX screen and a BDD it link, moved under another sub-epic"):
        with before.all:
            self.project = _project("story.move_under", file=MAP_FILE, read_path=_STORY, parent={"file": MAP_FILE, "read_path": "sell-books/pay"})
            self.ux = self.project.text_of(_UX_FILE)

        with it("should lead the screen's links to the story and its scenario to their new paths"):
            expect(_paths_linked(self.ux)).to(equal(["sell-books/pay/add-book-to-cart", "sell-books/pay/add-book-to-cart/add-one-book"]))

        with it("should lead the BDD it's link to the scenario to its new path"):
            expect(_paths_linked(self.project.text_of(_SPEC))).to(contain("sell-books/pay/add-book-to-cart/add-one-book"))

    with description("a UX screen a nav component and a transition link, in the same map, renamed"):
        with before.all:
            self.project = ShopProject()
            self.project.server.invoke("screen.rename", {"file": SHOP_MAP, "read_path": DETAILS, "name": "Book Page"})
            self.map = json.loads((self.project.root / SHOP_MAP).read_text(encoding="utf-8"))

        with it("should leave no link to the screen's old path in the map"):
            expect(re.findall(r'"(?:path|from_screen|to_screen|destination)": "(?:shop/)?book-details"', json.dumps(self.map))).to(be_empty)

        with it("should lead the nav component's link to the screen's new path"):
            expect([nav.get("destinations") for nav in self.map["nav_components"] if nav["name"] == "Top Nav"]).to(equal([[{"path": "book-list"}, {"path": "book-page"}]]))

    with description("a UX screen an interaction of its own control leads back to, renamed"):
        with before.all:
            self.project = ShopProject()
            self.project.server.invoke("screen.rename", {"file": SHOP_MAP, "read_path": LIST, "name": "Book Shelf"})
            self.map = json.loads((self.project.root / SHOP_MAP).read_text(encoding="utf-8"))

        with it("should lead the interaction's destination, held under the screen, to the screen's new path"):
            expect(re.findall(r'"path": "book-list"', json.dumps(self.map))).to(be_empty)

    with description("a DDD class a scenario's step and a UX screen link, renamed"):
        with before.all:
            with _WritesFailed() as self.failed:
                self.project = _project("domain-class.rename", file=_MODEL, read_path="ordering/cart/cart-line", name="CartItem")

        with it("should write the rename in every format, no write after its answer failing"):
            expect(self.failed.messages).to(be_empty)

        with it("should lead the step's link to the class's new heading"):
            expect(self.project.text_of(_SCENARIOS)).to(contain("*Then* the cart holds one [CartItem](../../../.context/domain-model.md#cartitem-value-object)"))

        with it("should lead the screen's domain term to the class's new heading"):
            expect(json.loads(self.project.text_of(_UX_FILE))["screens"][0]["domain_terms"]).to(equal(["[CartItem](../.context/domain-model.md#cartitem-value-object)"]))

    with description("a DDD class a scenario's step links, moved under another aggregate"):
        with before.all:
            self.project = _project("domain-class.move_under", file=_MODEL, read_path="ordering/cart/cart-line", parent="ordering/order")

        with it("should keep the step's link to the class's heading, which the move leaves as it was"):
            expect(self.project.text_of(_SCENARIOS)).to(contain(f"*Then* the cart holds one {_CART_LINE}"))

        with it("should keep the step naming the class at its new path"):
            expect(_named_by_step(self.project)).to(equal(["ordering/order/cart-line"]))

    with description("a Clean Engineering class another class declares and a BDD describe aligns with, renamed"):
        with before.all:
            self.project = _project("ooad-class.rename", file=_CODE_MODEL, read_path="tools/queue", name="WorkQueue")
            self.model = self.project.text_of(_CODE_MODEL)

        with it("should rename the class in the other class's declarations"):
            expect(self.model).to(contain("## GivenAnswer : WorkQueue\n"))

        with it("should rename the class in the type of the other class's member"):
            expect(self.model).to(contain("queue: WorkQueue\n"))

        with it("should lead the describe's link to the class's new path"):
            expect(self.project.text_of(_SPEC)).to(contain("# aligns with: [WorkQueue](#tools/work-queue)"))

        with it("should lead the module card's prose link to the class's new heading, in the class's new name"):
            expect(self.project.text_of(_CODE_CARD)).to(contain("Each chat keeps a [WorkQueue](tools-model.md#workqueue), "))

        with it("should lead the module card's prose link to the heading of the class that extends it, which the rename rewords"):
            expect(self.project.text_of(_CODE_CARD)).to(contain("waits as a [GivenAnswer](tools-model.md#givenanswer--workqueue).\n"))

    with description("a Clean Engineering class given other bases, a module card's prose linking its heading"):
        with before.all:
            self.project = _project("ooad-class.set_bases", file=_CODE_MODEL, read_path="tools/given-answer", bases=[])
            self.card = self.project.text_of(_CODE_CARD)

        with it("should lead the prose link to the heading as the edit rewords it"):
            expect(self.card).to(contain("waits as a [GivenAnswer](tools-model.md#givenanswer).\n"))

        with it("should leave the prose link to the heading the edit leaves as it was"):
            expect(self.card).to(contain(f"Each chat keeps a {_QUEUE_LINE}, "))

    with description("a Clean Engineering class a BDD describe aligns with, moved to another module"):
        with before.all:
            self.project = _project("ooad-class.move_to", file=_CODE_MODEL, read_path="tools/queue", to="other")

        with it("should lead the describe's link to the class's new path"):
            expect(_paths_linked(self.project.text_of(_SPEC))).to(contain("other/queue"))
