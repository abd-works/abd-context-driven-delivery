"""The node tools a UX map kept in its JSON document lacked while 19 screens were merged into one (card 96079e08ad7e): a
screen's state set through its field, an interaction's example states, story and scenario links added to a screen or
a control, and a region moved to another screen or a control to another region with everything under it. Each writes
the map's document by path identity and keeps every link, on the file and on the knowledge graph; and a move of a
screen's links whose write on the other screen fails leaves every link on the screen, never on neither."""

import inspect
import json
from pathlib import Path
from unittest.mock import patch

from expects import contain, contain_exactly, equal, expect, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonContentType, JsonControl, JsonNavComponent, JsonRegion, JsonScreen, JsonTransition, JsonUxContext, JsonUxMap
from cdd_guidance.practices.ux.model.nodes import ContentType, InteractionNotFound, NavComponent, Transition
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap
from harness.agent_tools.tool_call import ToolCall
from harness.graph.field_text import FieldNotEditable, FieldTextUnreadable
from harness.graph.graph import Graph
from harness.graph.node_links import LinkNotWritable, LinkRequired
from harness.graph.node_move import NodeNotMovable
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNode, PersistentNodeNotFound
from harness.graph.write_failures import EditNotSaved
from space.session.sessions import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BROWSE = "sell-books/browse-books/browse-book-list"
_PICK = f"{_BROWSE}/pick-a-book"
_SORT = f"{_BROWSE}/sort-the-books"
_STORY_LINK = f"[Browse Book List](#{_BROWSE})"
_PICK_LINK = f"[Browse Book List › Pick a book](#{_PICK})"
_SORT_LINK = f"[Browse Book List › Sort the books](#{_SORT})"


def _step(place: str, words: str) -> str:
    return f"[Browse Book List › Pick a book › {words}](#{_PICK}/{place})"


_OPENS, _LISTED = _step("step-2", "the Customer opens the book list"), _step("step-3", "every book is listed")
_PICKS, _SHOWN = _step("step-4", "the Customer picks Dune"), _step("step-5", "Dune is shown")

_FILES = {
    ".context/story-map.md": "# (E) Sell Books\n## (E) Browse Books\n### (S) Customer --> Browse Book List\n",
    "story_tests/sell-books/browse-books/browse_books_story.test.md": (
        "# Sub-epic: Browse Books\n\n## Story: Browse Book List\n\n#### Scenario: Pick a book\n\n"
        "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
        "*When* the Customer picks Dune\n*Then* Dune is shown\n"
        "\n#### Scenario: Sort the books\n\n*Given* a Customer\n*When* the Customer sorts by title\n*Then* the books are sorted\n"
    ),
}
_MAP_FILE = "shop/ux.json"
_MAP = JsonUxMap().parse(json.dumps({"name": "Shop", "context": {"notes": ["Cart opens from every screen"], "invariants": ["Tabs share chrome"]}, "screens": [
    {"name": "Book List", "shows": [_STORY_LINK], "shows_scenarios": [_PICK_LINK], "state": {"page": "home"},
     "interactions": [{"name": "open the list", "pair": {"when": _OPENS, "thens": [_LISTED]}, "state": {"page": "list"}}],
     "regions": [
         {"name": "Books", "area": "main", "controls": [
             {"name": "Open", "control_type": "button", "shows_scenarios": [_PICK_LINK],
              "interactions": [{"name": "pick Dune", "pair": {"when": _PICKS, "thens": [_SHOWN]}, "state": {"page": "book"}}]},
             {"name": "Sort", "control_type": "button"}]},
         {"name": "Filters"}]},
    {"name": "Book Details", "state": {"page": "book"}, "regions": [{"name": "Details", "controls": [{"name": "Back", "control_type": "link"}]}]},
], "transitions": [
    {"name": "Open Details", "from_screen": {"path": "book-list"}, "to_screen": {"path": "book-details"}, "trigger": "open", "nav_type": "action"},
    {"name": "Back To List", "from_screen": {"path": "book-details"}, "to_screen": {"path": "book-list"}, "trigger": "back", "nav_type": "action"},
], "content_types": [
    {"name": "Book", "hierarchy": "Shop > Book", "key_actions": ["open"]},
    {"name": "Review", "hierarchy": "Book > Review", "key_actions": ["write"]},
], "nav_components": [
    {"name": "Top Nav", "ux_type": "top nav", "destinations": [{"path": "book-list"}, {"path": "book-details"}]},
    {"name": "Footer", "ux_type": "footer", "destinations": [{"path": "book-list"}]},
]})).save()


# The context file beside the map, holding the context the map's JSON document holds, and a line a person wrote.
_CONTEXT_FILE = "shop/.context/ux-context.md"
_CONTEXT_FILE_TEXT = ("# UX context\n\nScope: [Shop](#shop)\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n"
                      "- Cart opens from every screen\n\nAsk the shop about returns\n")
_CONTEXT_FILE_EMPTIED = "# UX context\n\nScope: [Shop](#shop)\n\n## Invariants\n\n## Notes\n\nAsk the shop about returns\n"


class _Shop:
    """The shop's story map, scenarios and UX map in a folder of their own, read into one graph by Stories and UX; with
    context_file, the text of the context file beside the map; with markdown, the format that writes that file chosen
    for the session the map is worked in, as it is with a context file; served, read into the graph of the session a call
    of the cdd server works in, so its change log can be synched."""

    def __init__(self, context_file: str = "", markdown: bool = False, served: bool = False) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for relative, text in {**_FILES, _MAP_FILE: _MAP, **({_CONTEXT_FILE: context_file} if context_file else {})}.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.call = ToolCall({}, self.root)
        self.graph = self.call.session.graph if served else Graph()
        self.graph.load_files(str(self.root), list(("ux", "stories")), ["."])
        if (context_file or markdown) and not served:
            self.graph.practices.named("ux").work_in(Sessions(self.root).named("main").practices["ux"])
        if context_file or markdown:
            self.graph.active_formats = ["markdown"]
        self.ux = self.graph.practices.named("ux").reading.in_graph

    @property
    def text(self) -> str:
        return (self.root / _MAP_FILE).read_text(encoding="utf-8")

    @property
    def screens(self) -> list[dict]:
        return json.loads(self.text)["screens"]

    @property
    def transitions(self) -> list[dict]:
        return json.loads(self.text)["transitions"]

    @property
    def content_types(self) -> list[dict]:
        return json.loads(self.text)["content_types"]

    @property
    def nav_components(self) -> list[dict]:
        return json.loads(self.text)["nav_components"]

    @property
    def context_file(self) -> str:
        return (self.root / _CONTEXT_FILE).read_text(encoding="utf-8")

    def context_file_under(self, heading: str) -> list[str]:
        """The lines of the context file under heading, up to the next heading."""
        lines = self.context_file.splitlines()
        at = lines.index(f"## {heading}") + 1
        return lines[at:next((index for index in range(at, len(lines)) if lines[index].startswith("## ")), len(lines))]

    @property
    def context(self) -> dict:
        return json.loads(self.text)["context"]

    def context_removed(self, refused: str = "", writes: range = range(0)) -> None:
        """Take the map's context out as its tool does, kept in the change log, on a disk that refuses each write of
        the file called refused whose count, from 0, is among writes."""
        texts, made = self.graph.file_texts, []
        write = texts.write

        def written(path, lines) -> None:
            if Path(path).name == refused:
                made.append(path)
                if len(made) - 1 in writes:
                    raise PermissionError(13, "Permission denied", str(path))
            write(path, lines)

        with patch.object(texts, "write", written):
            self.tool(JsonUxContext, "UxContext", "context").remove()

    @property
    def logged(self) -> list[str]:
        """The operation of each change the log keeps, in the order made."""
        return [change.operation for change in self.graph.changes.after(0)]

    def destinations(self, name: str) -> list[str]:
        """The paths of the screens the nav component called name leads to, by its destinations edges."""
        nav = self.node("NavComponent", name)
        return [edge.child.path for edge in self.ux.edge_index.from_parent("destinations", nav)]

    def held(self, kind: str) -> list[str]:
        """The paths of the map's children by its edges of kind, in the order the graph holds them."""
        return [edge.child.path for edge in self.ux.edge_index.from_parent(kind, self.node("UxMap", "Shop"))]

    def joined(self, name: str) -> list[tuple[str, str]]:
        """The paths of the screens the transition called name leaves from and goes to, by its from and to edges."""
        transition = self.node("Transition", name)
        return [(kind, edge.child.path) for kind in ("from_screen", "to_screen") for edge in self.ux.edge_index.from_parent(kind, transition)]

    def record(self, *names: str) -> dict:
        """The record at names, from a screen down through its regions and controls."""
        record = next(each for each in self.screens if each["name"] == names[0])
        for name in names[1:]:
            record = next(each for each in record.get("regions", []) + record.get("controls", []) if each["name"] == name)
        return record

    def node(self, node_type: str, name: str):
        return next(node for node in self.ux.nodes(node_type) if node.name == name)

    def tool(self, kind, node_type: str, name: str):
        node = self.node(node_type, name)
        return node if isinstance(node, kind) else kind.from_graph_node(node, self.graph.practices.named("ux"), _MAP_FILE)

    def read_again(self) -> "_Shop":
        self.graph = Graph()
        self.graph.load_files(str(self.root), list(("ux", "stories")), ["."])
        self.ux = self.graph.practices.named("ux").reading.in_graph
        return self

    @property
    def said(self) -> list:
        """Every node of the map, by its id, at its path and line, and the children of each in their order."""
        nodes = sorted((node.node_id, node.path, node.source.start_line) for node in self.ux.nodes() if node.source is not None)
        kinds = ("regions", "controls", "interactions", "shows", "when", "thens", "belongsTo", "transitions", "from_screen", "to_screen", "content_types", "nav_components", "destinations")
        edges = [(node.node_id, kind, [edge.child.path for edge in self.ux.edge_index.from_parent(kind, node)]) for node in self.ux.nodes() for kind in kinds]
        return [*nodes, *sorted(edge for edge in edges if edge[2])]

    def shown_on(self, path: str) -> list[str]:
        """The names of the UX nodes the Stories node at path is shown on, by its shownOn edges."""
        stories = self.graph.practices.named("stories").reading.in_graph
        return sorted(edge.child.name for node in stories.nodes_at_path(path) for edge in self.graph.edges.from_parent("shownOn", node))

    def paired(self, name: str) -> list[str]:
        """The places of the steps the interaction called name is paired with on the graph."""
        interaction = self.node("Interaction", name)
        return [edge.child.path.rsplit("/", 1)[-1] for kind in ("when", "thens") for edge in self.graph.edges.from_parent(kind, interaction)]


def _call(node, operation: str, *arguments, **named):
    """operation of node, as its tool makes it, unlogged."""
    return inspect.unwrap(getattr(type(node), operation))(node, *arguments, **named)


with description("a UX map kept in its JSON document, edited through the tools of its screens, regions and controls"):
    with context("a screen's state set through its field"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonScreen, "Screen", "Book List"), "edit_field", "state", '{"page": "shelf", "books": 3}')

        with it("should write the state on the screen's record"):
            expect(self.shop.record("Book List")["state"]).to(equal({"page": "shelf", "books": 3}))

        with it("should give the screen's node the state on the graph"):
            expect(self.shop.node("Screen", "Book List").get_fact("state")).to(equal({"page": "shelf", "books": 3}))

    with context("a screen's state set to text that is no JSON object"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text

        with it("should refuse it"):
            expect(lambda: _call(self.shop.tool(JsonScreen, "Screen", "Book List"), "edit_field", "state", "shelf")).to(raise_error(FieldTextUnreadable))

        with it("should write no line"):
            expect(self.shop.text).to(equal(self.before))

    with context("an interaction of a control given example states"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonControl, "Control", "Open"), "set_interaction_example_states", "pick Dune", {"row-1": {"page": "dune"}})

        with it("should write them as the interaction's examples on its record"):
            expect(self.shop.record("Book List", "Books", "Open")["interactions"][0]["examples"]).to(equal({"row-1": {"page": "dune"}}))

        with it("should keep its pair and its state"):
            written = self.shop.record("Book List", "Books", "Open")["interactions"][0]
            expect((written["pair"]["when"], written["state"])).to(equal((_PICKS, {"page": "book"})))

        with it("should give the interaction's node the example states on the graph"):
            expect(self.shop.node("Interaction", "pick Dune").get_fact("example_states")).to(equal({"row-1": {"page": "dune"}}))

    with context("example states given to an interaction the screen does not carry out"):
        with before.all:
            self.shop = _Shop()

        with it("should refuse them"):
            expect(lambda: _call(self.shop.tool(JsonScreen, "Screen", "Book List"), "set_interaction_example_states", "close the list", {})).to(
                raise_error(InteractionNotFound))

    with context("story and scenario links added to a control"):
        with before.all:
            self.shop = _Shop()
            for relation, target in (("shows_scenarios", _SORT_LINK), ("shows", _STORY_LINK), ("shows_scenarios", _SORT_LINK)):
                _call(self.shop.tool(JsonControl, "Control", "Sort"), "link", relation, target)

        with it("should write each once on the control's record"):
            written = self.shop.record("Book List", "Books", "Sort")
            expect((written["shows"], written["shows_scenarios"])).to(equal(([_STORY_LINK], [_SORT_LINK])))

        with it("should show the scenario on the control on the graph"):
            expect(self.shop.shown_on(_SORT)).to(equal(["Sort"]))

        with it("should keep what the screen shows"):
            expect(self.shop.shown_on(_BROWSE)).to(equal(["Book List", "Sort"]))

    with context("a link added whose path names nothing"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text

        with it("should refuse it"):
            expect(lambda: _call(self.shop.tool(JsonScreen, "Screen", "Book Details"), "link", "shows", "sell-books/gone")).to(
                raise_error(LinkNotWritable))

        with it("should write no line"):
            expect(self.shop.text).to(equal(self.before))

    with context("a region moved to another screen"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonRegion, "Region", "Books"), "move_under", "shop/book-details")

        with it("should take it off its screen's record"):
            expect([each["name"] for each in self.shop.record("Book List")["regions"]]).to(equal(["Filters"]))

        with it("should write it last among the other screen's regions"):
            expect([each["name"] for each in self.shop.record("Book Details")["regions"]]).to(equal(["Details", "Books"]))

        with it("should write its controls, with their links and interactions, under it"):
            written = self.shop.record("Book Details", "Books", "Open")
            expect((written["shows_scenarios"], written["interactions"][0]["pair"]["when"])).to(equal(([_PICK_LINK], _PICKS)))

        with it("should hold it under the other screen on the graph"):
            expect(self.shop.node("Region", "Books").path).to(equal("shop/book-details/books"))

        with it("should show the scenario on its control on the graph"):
            expect(self.shop.shown_on(_PICK)).to(equal(["Book List", "Open"]))

        with it("should pair its control's interaction with its steps on the graph"):
            expect(self.shop.paired("pick Dune")).to(equal(["step-4", "step-5"]))

        with it("should hold the same once the map is read again"):
            shop = self.shop.read_again()
            expect((shop.node("Region", "Books").path, shop.shown_on(_PICK), shop.paired("pick Dune"))).to(
                equal(("shop/book-details/books", ["Book List", "Open"], ["step-4", "step-5"])))

    # Card 5ae2dc4aa73f: a node the graph holds at no line, as a saved graph keeps one its read placed at none, has no
    # record of its own in the file, and its move is refused through the check every node's own span goes through.
    with context("a region the graph holds at no line, moved to another screen"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text
            region = self.shop.node("Region", "Books")
            region.source.start_line = region.source.end_line = 0
            try:
                _call(self.shop.tool(JsonRegion, "Region", "Books"), "move_under", "shop/book-details")
                self.refused = None
            except OwnLinesNotWritten as refused:
                self.refused = refused

        with it("should refuse the move, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should write no line"):
            expect(self.shop.text).to(equal(self.before))

    with context("a control moved to a region of another screen"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonControl, "Control", "Open"), "move_under", "shop/book-details/details")

        with it("should take it off its region's record"):
            expect([each["name"] for each in self.shop.record("Book List", "Books")["controls"]]).to(equal(["Sort"]))

        with it("should write it, with its links and interactions, last among the other region's controls"):
            written = self.shop.record("Book Details", "Details")["controls"]
            expect([(each["name"], each.get("shows_scenarios"), len(each.get("interactions", []))) for each in written]).to(
                equal([("Back", [], 0), ("Open", [_PICK_LINK], 1)]))

        with it("should hold it under the other region on the graph, its interaction paired"):
            expect((self.shop.node("Control", "Open").path, self.shop.paired("pick Dune"))).to(
                equal(("shop/book-details/details/open", ["step-4", "step-5"])))

    with context("a control moved to a region written above it"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonControl, "Control", "Back"), "move_under", "shop/book-list/filters")

        with it("should write it under the region above and take it off its own"):
            expect(([each["name"] for each in self.shop.record("Book List", "Filters")["controls"]], self.shop.record("Book Details", "Details")["controls"])).to(
                equal((["Back"], [])))

        with it("should keep every other record as it was"):
            expect(self.shop.record("Book List", "Books", "Open")["interactions"][0]["pair"]).to(equal({"when": _PICKS, "thens": [_SHOWN]}))

        with it("should hold the same once the map is read again"):
            shop = self.shop.read_again()
            expect((shop.node("Control", "Back").path, shop.paired("pick Dune"))).to(equal(("shop/book-list/filters/back", ["step-4", "step-5"])))

    with context("a control moved to another region, before a control there"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonControl, "Control", "Open"), "move_under", "shop/book-details/details", before="shop/book-details/details/back")

        with it("should write it just before that control"):
            expect([each["name"] for each in self.shop.record("Book Details", "Details")["controls"]]).to(equal(["Open", "Back"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a control moved to the last place of its own region"):
        with before.all:
            self.shop = _Shop()
            self.before = [each["name"] for each in self.shop.record("Book List", "Books")["controls"]]
            first = self.before[0]
            _call(self.shop.tool(JsonControl, "Control", first), "move_under", "shop/book-list/books")

        with it("should write it after every other control of the region"):
            expect([each["name"] for each in self.shop.record("Book List", "Books")["controls"]]).to(equal([*self.before[1:], self.before[0]]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a region added to a screen, before a region there"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonScreen, "Screen", "Book List"), "new_region", "Basket", "side", "shop/book-list/books")

        with it("should write it just before that region"):
            expect([each["name"] for each in self.shop.record("Book List")["regions"]]).to(equal(["Basket", "Books", "Filters"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a region moved to a path no screen is at"):
        with it("should refuse it, naming the screens it can go to"):
            shop = _Shop()
            expect(lambda: _call(shop.tool(JsonRegion, "Region", "Books"), "move_under", "shop/checkout")).to(
                raise_error(PersistentNodeNotFound, contain("shop/book-details, shop/book-list")))

    with context("a region moved to a screen holding a region of its name"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonScreen, "Screen", "Book Details"), "new_region", "Filters")
            self.before = self.shop.text

        with it("should refuse it, naming the region already there"):
            expect(lambda: _call(self.shop.tool(JsonRegion, "Region", "Filters"), "move_under", "shop/book-details")).to(
                raise_error(NodeNotMovable, contain("shop/book-details/filters")))

        with it("should write no line"):
            expect(self.shop.text).to(equal(self.before))

    with context("a screen's links moved to another screen whose write fails"):
        with before.all:
            self.shop = _Shop()
            made = PersistentNode.rendered

            def refused_on_details(node, operation, **arguments):
                if node._graph_node.name == "Book Details":
                    raise OSError("the other screen's write failed")
                return made(node, operation, **arguments)

            PersistentNode.rendered = refused_on_details
            try:
                _call(self.shop.tool(JsonScreen, "Screen", "Book List"), "move_shown_to", self.shop.tool(JsonScreen, "Screen", "Book Details"),
                      [_STORY_LINK, _PICK_LINK])
            except OSError:
                pass
            finally:
                PersistentNode.rendered = made

        with it("should keep every link on the screen"):
            written = self.shop.record("Book List")
            expect((written["shows"], written["shows_scenarios"])).to(equal(([_STORY_LINK], [_PICK_LINK])))

    with context("a transition added to the map"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxMap, "UxMap", "Shop"), "new_transition", "Check Out", "pay", "top nav")

        with it("should write its record with its trigger and kind of navigation after the map's transitions"):
            expect(self.shop.transitions[-1]).to(equal({"type": "Transition", "name": "Check Out", "from_screen": None, "to_screen": None,
                                                        "trigger": "pay", "nav_type": "top nav"}))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a transition added to the map and linked from one screen to another"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxMap, "UxMap", "Shop"), "new_transition", "Reopen List", "reopen")
            transition = self.shop.tool(JsonTransition, "Transition", "Reopen List")
            _call(transition, "link", "from_screen", "shop/book-details")
            _call(self.shop.tool(JsonTransition, "Transition", "Reopen List"), "link", "to_screen", "[Book List](#shop/book-list)")

        with it("should write the screens it joins by their paths in its record"):
            written = self.shop.transitions[-1]
            expect((written["from_screen"], written["to_screen"])).to(equal(({"path": "book-details"}, {"path": "book-list"})))

        with it("should join it to those screens on the graph"):
            expect(self.shop.joined("Reopen List")).to(equal(self.shop.read_again().joined("Reopen List")))

    with context("a transition added to the map with the screens it joins"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxMap, "UxMap", "Shop"), "new_transition", "Reopen List", "reopen",
                  from_screen="shop/book-details", to_screen="[Book List](#shop/book-list)")

        with it("should write both screens by their paths in its record"):
            written = self.shop.transitions[-1]
            expect((written["from_screen"], written["to_screen"])).to(equal(({"path": "book-details"}, {"path": "book-list"})))

        with it("should join it to both screens on the graph, as a read of the map again does"):
            joined = [("from_screen", "shop/book-details"), ("to_screen", "shop/book-list")]
            expect((self.shop.joined("Reopen List"), self.shop.read_again().joined("Reopen List"))).to(equal((joined, joined)))

        with it("should give each drawing an arrow between them to draw"):
            drawn = self.shop.graph.practices.named("ux").formats.drawn_in(self.shop.graph, [self.shop.root / _MAP_FILE])
            expect(drawn.transitions[-1].drawn_ids).to(equal(Transition("Reopen List", 0).joining(drawn.screens[1], drawn.screens[0]).drawn_ids))

    with context("a transition added to the map with a screen the map does not hold"):
        with before.all:
            self.shop = _Shop()

        with it("should be refused naming that screen, the map left as it was"):
            before_add = self.shop.text
            shop = self.shop.tool(JsonUxMap, "UxMap", "Shop")
            expect(lambda: _call(shop, "new_transition", "Check Out", from_screen="shop/book-list", to_screen="shop/cart")).to(
                raise_error(ScreenNotOnMap, contain("shop/cart")))
            expect(self.shop.text).to(equal(before_add))

    with context("a transition relinked to leave from another screen"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonTransition, "Transition", "Open Details"), "relink", "from_screen", "shop/book-list", "[Book Details](#shop/book-details)")

        with it("should write the other screen in its record in the place of the one it left"):
            written = self.shop.transitions[0]
            expect((written["from_screen"], written["to_screen"])).to(equal(({"path": "book-details"}, {"path": "book-details"})))

        with it("should join it on the graph from the other screen alone, as a read of the map again does"):
            joined = [("from_screen", "shop/book-details"), ("to_screen", "shop/book-details")]
            expect((self.shop.joined("Open Details"), self.shop.read_again().joined("Open Details"))).to(equal((joined, joined)))

    with context("a transition renamed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonTransition, "Transition", "Open Details"), "rename", "Show Details")

        with it("should write its new name in its record"):
            expect([each["name"] for each in self.shop.transitions]).to(equal(["Show Details", "Back To List"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a transition's trigger and kind of navigation edited"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonTransition, "Transition", "Back To List"), "edit_field", "trigger", "close")
            _call(self.shop.tool(JsonTransition, "Transition", "Back To List"), "edit_field", "nav_type", "tab")

        with it("should write them in its record"):
            written = self.shop.transitions[1]
            expect((written["trigger"], written["nav_type"])).to(equal(("close", "tab")))

        with it("should give its node them on the graph"):
            node = self.shop.node("Transition", "Back To List")
            expect((node.get_fact("trigger"), node.get_fact("nav_type"))).to(equal(("close", "tab")))

    with context("a transition's screens edited as fields"):
        with before.all:
            self.shop = _Shop()
            self.transition = self.shop.tool(JsonTransition, "Transition", "Open Details")

        with it("should refuse the screen it leaves, saying it is a link its link and relink tools change"):
            expect(lambda: _call(self.transition, "edit_field", "from_screen", "shop/book-details")).to(
                raise_error(FieldNotEditable, contain("is a link", "link, unlink and relink tools")))

        with it("should refuse the screen it goes to, saying it is a link its link and relink tools change"):
            expect(lambda: _call(self.transition, "edit_field", "to_screen", "shop/book-list")).to(
                raise_error(FieldNotEditable, contain("is a link", "link, unlink and relink tools")))

        with it("should say in its field tool's description that its link and relink tools set them"):
            expect(inspect.getdoc(inspect.unwrap(Transition.edit_field))).to(contain("transition.link", "transition.relink"))

        with it("should say in the map's new transition tool's description that its link and relink tools set them"):
            expect(inspect.getdoc(inspect.unwrap(JsonUxMap.new_transition))).to(contain("transition.link", "transition.relink"))

    with context("a transition moved before another"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonTransition, "Transition", "Back To List"), "move_before", self.shop.tool(JsonTransition, "Transition", "Open Details"))

        with it("should write it just before that transition"):
            expect([each["name"] for each in self.shop.transitions]).to(equal(["Back To List", "Open Details"]))

        with it("should hold the map's transitions in that order on the graph, as a read of the map again does"):
            order = ["shop/back-to-list", "shop/open-details"]
            expect((self.shop.held("transitions"), self.shop.read_again().held("transitions"))).to(equal((order, order)))

    with context("a transition removed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonTransition, "Transition", "Open Details"), "remove")

        with it("should take its record out of the map"):
            expect([each["name"] for each in self.shop.transitions]).to(equal(["Back To List"]))

        with it("should take it off the graph"):
            expect([node.name for node in self.shop.ux.nodes("Transition")]).to(equal(["Back To List"]))

    with context("a content type added to the map"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxMap, "UxMap", "Shop"), "new_content_type", "Author", "Book > Author")
        with it("should write its record with its hierarchy after the map's content types"):
            expect(self.shop.content_types[-1]).to(equal({"type": "ContentType", "name": "Author", "hierarchy": "Book > Author", "key_actions": []}))

        with it("should hold it on the graph at the path of its name on the map"):
            expect([node.path for node in self.shop.ux.nodes("ContentType")]).to(equal(["shop/book", "shop/review", "shop/author"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a content type renamed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonContentType, "ContentType", "Review"), "rename", "Book Review")
        with it("should write its new name in its record"):
            expect([each["name"] for each in self.shop.content_types]).to(equal(["Book", "Book Review"]))

        with it("should hold it on the graph at the path of its new name"):
            expect([node.path for node in self.shop.ux.nodes("ContentType")]).to(equal(["shop/book", "shop/book-review"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a content type's hierarchy and key actions edited"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonContentType, "ContentType", "Book"), "edit_field", "hierarchy", "Catalogue > Book")
            _call(self.shop.tool(JsonContentType, "ContentType", "Book"), "edit_field", "key_actions", '["open", "buy"]')
        with it("should write them in its record"):
            written = self.shop.content_types[0]
            expect((written["hierarchy"], written["key_actions"])).to(equal(("Catalogue > Book", ["open", "buy"])))

        with it("should give its node them on the graph"):
            node = self.shop.node("ContentType", "Book")
            expect((node.get_fact("hierarchy"), node.get_fact("key_actions"))).to(equal(("Catalogue > Book", ["open", "buy"])))

    with context("a content type moved before another"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonContentType, "ContentType", "Review"), "move_before", self.shop.tool(JsonContentType, "ContentType", "Book"))
        with it("should write it just before that content type"):
            expect([each["name"] for each in self.shop.content_types]).to(equal(["Review", "Book"]))

    with context("a content type removed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonContentType, "ContentType", "Book"), "remove")
        with it("should take its record out of the map"):
            expect([each["name"] for each in self.shop.content_types]).to(equal(["Review"]))

        with it("should take it off the graph"):
            expect([node.name for node in self.shop.ux.nodes("ContentType")]).to(equal(["Review"]))

    with context("a nav component added to the map"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxMap, "UxMap", "Shop"), "new_nav_component", "Side Bar", "side nav")
        with it("should write its record with its type after the map's nav components"):
            expect(self.shop.nav_components[-1]).to(equal({"type": "NavComponent", "name": "Side Bar", "ux_type": "side nav", "destinations": []}))

        with it("should hold it on the graph at the path of its name on the map"):
            expect([node.path for node in self.shop.ux.nodes("NavComponent")]).to(equal(["shop/top-nav", "shop/footer", "shop/side-bar"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a nav component renamed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Footer"), "rename", "Page Footer")
        with it("should write its new name in its record"):
            expect([each["name"] for each in self.shop.nav_components]).to(equal(["Top Nav", "Page Footer"]))

        with it("should hold it on the graph at the path of its new name"):
            expect([node.path for node in self.shop.ux.nodes("NavComponent")]).to(equal(["shop/top-nav", "shop/page-footer"]))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("a nav component's type edited"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Footer"), "edit_field", "ux_type", "bottom tabs")
        with it("should write it in its record"):
            expect(self.shop.nav_components[1]["ux_type"]).to(equal("bottom tabs"))

        with it("should give its node it on the graph"):
            expect(self.shop.node("NavComponent", "Footer").get_fact("ux_type")).to(equal("bottom tabs"))

    with context("a nav component's destinations linked, unlinked and relinked"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Footer"), "link", "destinations", "[Book Details](#shop/book-details)")
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"), "unlink", "destinations", "shop/book-details")
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"), "relink", "destinations", "shop/book-list", "shop/book-details")
        with it("should write the screens it leads to by their paths in its record"):
            written = [each["destinations"] for each in self.shop.nav_components]
            expect(written).to(equal([[{"path": "book-details"}], [{"path": "book-list"}, {"path": "book-details"}]]))

        with it("should lead it to those screens on the graph"):
            led = [["shop/book-details"], ["shop/book-list", "shop/book-details"]]
            expect(([self.shop.destinations(name) for name in ("Top Nav", "Footer")],
                    [self.shop.read_again().destinations(name) for name in ("Top Nav", "Footer")])).to(equal((led, led)))

    with context("a nav component's destination linked again after the one it leads to"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"), "unlink", "destinations", "shop/book-list")
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"), "link", "destinations", "[Book List](#shop/book-list)")

        with it("should write it after the screen it leads to in its record"):
            expect(self.shop.nav_components[0]["destinations"]).to(equal([{"path": "book-details"}, {"path": "book-list"}]))

        with it("should lead it to the screens in that order on the graph, as a read of the map again does"):
            order = ["shop/book-details", "shop/book-list"]
            expect((self.shop.destinations("Top Nav"), self.shop.read_again().destinations("Top Nav"))).to(equal((order, order)))

    with context("a nav component moved before another"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Footer"), "move_before", self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"))
        with it("should write it just before that nav component"):
            expect([each["name"] for each in self.shop.nav_components]).to(equal(["Footer", "Top Nav"]))

    with context("a nav component removed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonNavComponent, "NavComponent", "Top Nav"), "remove")
        with it("should take its record out of the map"):
            expect([each["name"] for each in self.shop.nav_components]).to(equal(["Footer"]))

        with it("should take it off the graph"):
            expect([node.name for node in self.shop.ux.nodes("NavComponent")]).to(equal(["Footer"]))

    with context("the map's context renamed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxContext, "UxContext", "context"), "rename", "Shop Notes")
        with it("should write its new name in its record"):
            expect(self.shop.context["name"]).to(equal("Shop Notes"))

        with it("should hold on the graph what a read of the map again gives"):
            expect(self.shop.said).to(equal(self.shop.read_again().said))

    with context("the map's context's notes and invariants edited"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxContext, "UxContext", "context"), "edit_field", "notes", '["Cart opens from every screen", "Search is on every page"]')
            _call(self.shop.tool(JsonUxContext, "UxContext", "context"), "edit_field", "invariants", '["Prices show in one currency"]')
        with it("should write them in its record"):
            written = self.shop.context
            expect((written["notes"], written["invariants"])).to(equal((["Cart opens from every screen", "Search is on every page"], ["Prices show in one currency"])))

        with it("should give its node them on the graph"):
            node = self.shop.node("UxContext", "context")
            expect((node.get_fact("notes"), node.get_fact("invariants"))).to(equal((["Cart opens from every screen", "Search is on every page"], ["Prices show in one currency"])))

    with context("the map's context's notes and invariants edited, with a context file beside the map"):
        with before.all:
            self.shop = _Shop(_CONTEXT_FILE_TEXT)
            self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("notes", '["Cart opens from every screen", "Search is on every page"]')
            self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("invariants", '["Prices show in one currency"]')

        with it("should write the notes as the bullets under the context file's Notes heading"):
            expect(self.shop.context_file_under("Notes")).to(equal(["- Cart opens from every screen", "- Search is on every page", "", "Ask the shop about returns"]))

        with it("should write the invariants as the bullets under the context file's Invariants heading"):
            expect(self.shop.context_file_under("Invariants")).to(equal(["- Prices show in one currency", ""]))

        with it("should keep every other line of the context file"):
            expect(self.shop.context_file.splitlines()[:3]).to(equal(["# UX context", "", "Scope: [Shop](#shop)"]))

    with context("the map's context's notes edited to those it holds, with a context file beside the map"):
        with before.all:
            self.shop = _Shop(_CONTEXT_FILE_TEXT)
            self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("notes", '["Cart opens from every screen"]')

        with it("should leave the context file as it was"):
            expect(self.shop.context_file).to(equal(_CONTEXT_FILE_TEXT))

    with context("the map's context's notes edited, with no context file beside the map"):
        with before.all:
            self.shop = _Shop(markdown=True)
            self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("notes", '["Search is on every page"]')

        with it("should write no context file"):
            expect((self.shop.root / _CONTEXT_FILE).exists()).to(equal(False))

    with context("the map's context removed"):
        with before.all:
            self.shop = _Shop()
            _call(self.shop.tool(JsonUxContext, "UxContext", "context"), "remove")
        with it("should take its notes and invariants out of its record"):
            expect((self.shop.context["notes"], self.shop.context["invariants"])).to(equal(([], [])))

        with it("should keep the map's one context on the graph, holding none of them"):
            node = self.shop.node("UxContext", "context")
            expect((node.get_fact("notes"), node.get_fact("invariants"))).to(equal(([], [])))

    with context("a transition, a content type and a nav component loaded by their own kinds from a node of the graph"):
        with before.all:
            self.shop = _Shop()
            self.practice = self.shop.graph.practices.named("ux")

        with it("should load the transition as the JSON document writes it"):
            loaded = Transition.from_graph_node(self.shop.node("Transition", "Open Details"), self.practice, _MAP_FILE)
            expect(type(loaded)).to(equal(JsonTransition))

        with it("should load the content type as the JSON document writes it"):
            loaded = ContentType.from_graph_node(self.shop.node("ContentType", "Book"), self.practice, _MAP_FILE)
            expect(type(loaded)).to(equal(JsonContentType))

        with it("should load the nav component as the JSON document writes it"):
            loaded = NavComponent.from_graph_node(self.shop.node("NavComponent", "Top Nav"), self.practice, _MAP_FILE)
            expect(type(loaded)).to(equal(JsonNavComponent))

    with context("the map's context removed, with a context file beside the map"):
        with before.all:
            self.shop = _Shop(_CONTEXT_FILE_TEXT)
            self.shop.context_removed()

        with it("should keep one change in the log"):
            expect(len(self.shop.logged)).to(equal(1))

        with it("should take every bullet out of the context file and keep its other lines"):
            expect(self.shop.context_file).to(equal(_CONTEXT_FILE_EMPTIED))

    with context("the map's context removed on a disk that refuses a second write of the map"):
        with before.all:
            self.shop = _Shop()
            self.shop.context_removed("ux.json", range(1, 9))

        with it("should take both its notes and its invariants out of its record"):
            expect((self.shop.context["notes"], self.shop.context["invariants"])).to(equal(([], [])))

    with context("the map's context removed on a disk that refuses every write of the map"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text
            expect(lambda: self.shop.context_removed("ux.json", range(9))).to(raise_error(EditNotSaved))

        with it("should leave its record, its node and the change log as they were"):
            expect((self.shop.text, self.shop.node("UxContext", "context").get_fact("notes"), self.shop.logged)).to(equal((self.before, ["Cart opens from every screen"], [])))

    with context("the map's context removed on a disk that refuses the first write of the context file"):
        with before.all:
            self.shop = _Shop(_CONTEXT_FILE_TEXT, served=True)
            self.shop.context_removed("ux-context.md", range(1))
            self.refused = self.shop.context_file
            self.shop.graph.synch(self.shop.call)

        with it("should leave every bullet in the context file until the change log is synched"):
            expect(self.refused).to(equal(_CONTEXT_FILE_TEXT))

        with it("should take every bullet out of the context file once the change log is synched"):
            expect(self.shop.context_file).to(equal(_CONTEXT_FILE_EMPTIED))

    with context("the map's context's notes edited, with a context file a person shaped beside the map"):
        with before.all:
            self.shaped = ("# UX context\n\nThe shop sells to walk-in customers only.\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n"
                           "* Cart opens from\n  every screen\n\n### Printing\nThe receipt is one page.\n\n## Later\n- Gift cards\n")
            self.shop = _Shop(self.shaped)
            self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("notes", '["Cart opens from every page", "Search is on every page"]')

        with it("should change the lines of the notes edited alone"):
            expect(self.shop.context_file).to(equal(self.shaped.replace("  every screen\n", "  every page\n* Search is on every page\n")))

    with context("the map's context's notes put in an order the notes a person nested in the context file beside it cannot have"):
        with before.all:
            self.nested = _CONTEXT_FILE_TEXT.replace("- Cart opens from every screen\n", "- Cart opens from every screen\n  - It shows a count\n")
            self.shop = _Shop(self.nested, served=True)
            with patch.object(self.shop.graph, "failures_told") as self.told:
                self.shop.tool(JsonUxContext, "UxContext", "context").edit_field("notes", '["It shows a count", "Cart opens from every screen"]')

        with it("should leave the context file as it was, the failed write naming its lines"):
            expect(self.shop.context_file).to(equal(self.nested))
            expect([call.args[0].said for call in self.told.failed.call_args_list]).to(contain_exactly(contain("ux-context.md", "line 10")))

    with context("with a transition linked to leave from a second screen"):
        with before.all:
            self.shop = _Shop()
            self.before, self.refusal = self.shop.text, ""
            try:
                _call(self.shop.tool(JsonTransition, "Transition", "Open Details"), "link", "from_screen", "shop/book-details")
            except LinkNotWritable as refused:
                self.refusal = str(refused)

        with it("should refuse it, naming the screen it leaves from, with the map as it was"):
            expect((self.refusal, self.shop.text == self.before)).to(equal((
                "cannot link JsonTransition 'Open Details' to 'shop/book-details' by from_screen: its from_screen leads to [Book List](#shop/book-list) already, "
                "and the ux schema lets it lead to one node; to put this one in its place, relink it: transition.relink "
                '{"file": "shop/ux.json", "read_path": "shop/open-details", "relation": "from_screen", "old": "shop/book-list", "new": "shop/book-details"}',
                True,
            )))

    with context("with the one screen a transition leaves from, or goes to, linked no more"):
        with before.all:
            self.shop = _Shop()
            self.before, self.refused = self.shop.text, {}
            for relation, screen in (("from_screen", "shop/book-list"), ("to_screen", "shop/book-details")):
                try:
                    _call(self.shop.tool(JsonTransition, "Transition", "Open Details"), "unlink", relation, screen)
                except LinkRequired as refused:
                    self.refused[relation] = str(refused)

        with it("should refuse it, since the schema requires one, giving the relink that leads it elsewhere, with the map as it was"):
            said = ("cannot unlink JsonTransition 'Open Details' from '{screen}' by {relation}: it is the last, and the ux schema requires one; to lead it to another "
                    'Screen, relink it: transition.relink {{"file": "shop/ux.json", "read_path": "shop/open-details", "relation": "{relation}", "old": "{screen}", '
                    '"new": "<the path of another Screen>"}}')
            expect((self.refused, self.shop.text == self.before)).to(equal((
                {"from_screen": said.format(relation="from_screen", screen="shop/book-list"), "to_screen": said.format(relation="to_screen", screen="shop/book-details")}, True)))
