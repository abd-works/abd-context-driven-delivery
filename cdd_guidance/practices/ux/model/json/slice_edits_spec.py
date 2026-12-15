"""A UX map kept as the knowledge graph's slice, edited through the node tools of its map, screens, regions and controls,
as pml-web keeps its ux/ux.json: each edit made on the graph and the slice written again from it (*UxGraphSlice*), its
links into other practices named from the folders the project's config names (*LinkForm*), never the nested map the
json format writes, and a read of the slice again holding what the edit made."""

import inspect
import json
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice, is_graph_slice
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BROWSE = "sell-books/browse-books/browse-book-list"
_SCENARIO = f"{_BROWSE}/pick-a-book"
_OPENS = f"[Browse Book List › Pick a book › the Customer opens the book list](#{_SCENARIO}/step-2)"
_LISTED = f"[Browse Book List › Pick a book › every book is listed](#{_SCENARIO}/step-3)"
_PICKS = f"[Browse Book List › Pick a book › the Customer picks Dune](#{_SCENARIO}/step-4)"
_SHOWN = f"[Browse Book List › Pick a book › Dune is shown](#{_SCENARIO}/step-5)"
_STORY_TESTS = "story_tests/sell-books/browse-books/browse_books_story.test.md"
_FILES = {
    ".context/config.json": json.dumps({"practice_folders": {"stories": "tests", "ux": "ux"}}),
    "tests/.context/story-map.md": "# (E) Sell Books\n## (E) Browse Books\n### (S) Customer --> Browse Book List\n### (S) Customer --> Sort Books\n",
    f"tests/{_STORY_TESTS}": (
        "# Sub-epic: Browse Books\n\n## Story: Browse Book List\n\n#### Scenario: Pick a book\n\n"
        "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
        "*When* the Customer picks Dune\n*Then* Dune is shown\n"
        "\n## Story: Sort Books\n\n#### Scenario: Sort by title\n\n*Given* a Customer\n*When* the Customer sorts by title\n*Then* the books are sorted\n"
    ),
}
_MAP_FILE = "ux/ux.json"
_MAP = {"name": "Shop", "context": {"notes": ["Cart opens from every screen"], "invariants": ["Tabs share chrome"]}, "screens": [
    {"name": "Book List", "story_keys": [f"[Browse Book List](#{_BROWSE})"], "state": {"page": "home"},
     "regions": [{"name": "Books", "controls": [{"name": "Open", "control_type": "button"}]}]},
    {"name": "Book Details", "state": {"page": "book"}},
]}


class _SlicedShop:
    """The shop's story map and scenarios under tests/ and its UX map in ux/ux.json kept as the graph's slice, read into
    one graph from each practice's own folder, as pml-web's render reads them."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for relative, text in {**_FILES, _MAP_FILE: JsonUxMap().parse(json.dumps(_MAP)).save()}.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        # The nested map read once and written back as the graph's slice, as a render writes it.
        (self.root / _MAP_FILE).write_text(UxGraphSlice(self._read()).text_of("ux.json"), encoding="utf-8")
        self.graph = self._read()

    def _read(self) -> Graph:
        graph = Graph()
        graph.load_working_copy(str(self.root), {"stories": str(self.root / "tests"), "ux": str(self.root / "ux")}, force=True)
        return graph

    def read_again(self) -> "_SlicedShop":
        """The shop with its graph read again from the files as the edits left them."""
        self.graph = self._read()
        return self

    @property
    def held(self) -> dict:
        return json.loads((self.root / _MAP_FILE).read_text(encoding="utf-8"))

    def node(self, node_type: str, name: str):
        return next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes(node_type) if node.name == name)

    def tool_node(self, kind: str, name: str):
        """The node of kind a tool call loads for the graph's node called name, standing on the plain node the slice
        restored, as ``PersistentNode.load`` makes it."""
        from cdd_guidance.practices.ux.model.json.nodes import JsonControl, JsonRegion, JsonScreen, JsonUxContext

        made = {"UxMap": JsonUxMap, "UxContext": JsonUxContext, "Screen": JsonScreen, "Region": JsonRegion, "Control": JsonControl}[kind]
        return made.from_graph_node(self.node(kind, name), self.graph.practices.named("ux"), "ux.json")

    @property
    def context_held(self) -> list[tuple]:
        """The map's context on the graph: its path, notes and invariants."""
        contexts = self.graph.practices.named("ux").reading.in_graph.nodes("UxContext")
        return [(node.path, node.get_fact("notes"), node.get_fact("invariants")) for node in contexts]

    def slice_nodes(self, node_type: str) -> list[dict]:
        return [node for node in self.held["practices"]["ux"]["nodes"] if node["type"] == node_type]

    def slice_edges(self, kind: str, parent_name: str = "") -> list[str]:
        """The child of each edge of kind the slice keeps, from the node called parent_name when one is named."""
        ids = {node["node_id"]: node["name"] for node in self.held["practices"]["ux"]["nodes"]}
        return [edge["child"] for edge in self.held["practices"]["ux"]["edges"] if edge["kind"] == kind and (not parent_name or ids.get(edge["parent"]) == parent_name)]

    def joined(self, name: str) -> list[tuple[str, str]]:
        """The screens the graph's transition called name leaves from and goes to, each by its path."""
        transition = self.node("Transition", name)
        return [(kind, edge.child.path) for kind in ("from", "to") for edge in self.graph.edges.from_parent(kind, transition)]

    def paired(self, name: str) -> list[tuple[str, str]]:
        """Each step edge of the graph's interaction called name, its kind and the step's place."""
        interaction = self.node("Interaction", name)
        return [(kind, edge.child.path.rsplit("/", 1)[-1]) for kind in ("whenStep", "thenSteps") for edge in self.graph.edges.from_parent(kind, interaction)]


def _tool(node, operation: str, *arguments):
    """operation of node, as its tool makes it, unlogged."""
    return inspect.unwrap(getattr(type(node), operation))(node, *arguments)


with description("a UX map kept as the knowledge graph's slice, edited through its node tools"):
    with context("an interaction added to a screen"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "new_interaction", "pick a book", _PICKS, [_SHOWN], {"page": "book"})

        with it("should keep the file the graph's slice"):
            expect(is_graph_slice(self.shop.held)).to(be_true)

        with it("should write the interaction as a node of the slice with its state"):
            expect([(node["name"], node["facts"].get("state")) for node in self.shop.slice_nodes("Interaction")]).to(equal([("pick a book", {"page": "book"})]))

        with it("should write it under its screen"):
            expect([child.rsplit(":", 1)[-1] for child in self.shop.slice_edges("interactions", "Book List")]).to(equal(["Book List.pick a book"]))

        with it("should write its When and its Then as edges to the steps, named from the Stories practice's folder"):
            written = self.shop.slice_edges("whenStep") + self.shop.slice_edges("thenSteps")
            expect([child.split(":", 3)[:3] for child in written]).to(equal([["stories", "When", _STORY_TESTS], ["stories", "Then", _STORY_TESTS]]))

        with it("should link it to its pair on the graph"):
            expect(self.shop.paired("pick a book")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

        with it("should hold it and its pair once the slice is read again"):
            expect(self.shop.read_again().paired("pick a book")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

    with context("an interaction added to a control, then given another pair"):
        with before.all:
            self.shop = _SlicedShop()
            control = self.shop.tool_node("Control", "Open")
            _tool(control, "new_interaction", "open the list", _OPENS, [_LISTED], {"page": "list"})
            _tool(self.shop.tool_node("Control", "Open"), "set_interaction_pair", "open the list", _PICKS, [_SHOWN], {"page": "book"})

        with it("should write the new state on the interaction's node"):
            expect([node["facts"].get("state") for node in self.shop.slice_nodes("Interaction")]).to(equal([{"page": "book"}]))

        with it("should hold the new pair alone once the slice is read again"):
            expect(self.shop.read_again().paired("open the list")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

    with context("an interaction taken out of a screen"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "new_interaction", "pick a book", _PICKS, [_SHOWN], None)
            _tool(self.shop.tool_node("Screen", "Book List"), "remove_interaction", "pick a book")

        with it("should take its node out of the slice"):
            expect(self.shop.slice_nodes("Interaction")).to(equal([]))

        with it("should take its edges to its steps out of the slice"):
            expect(self.shop.slice_edges("whenStep") + self.shop.slice_edges("thenSteps")).to(equal([]))

    with context("a field of a screen edited"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "edit_field", "layout", "two columns")

        with it("should write the field among the screen's facts in the slice"):
            expect([node["facts"].get("layout") for node in self.shop.slice_nodes("Screen") if node["name"] == "Book List"]).to(equal(["two columns"]))

    with context("a story the screen shows pointed at another"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "relink", "shows", _BROWSE, "[Sort Books](#sell-books/browse-books/sort-books)")

        with it("should write the screen's shows edge to the other story, named from the Stories practice's folder"):
            expect(self.shop.slice_edges("shows", "Book List")).to(equal(["stories:Story:.context/story-map.md:Sort Books"]))

    with context("a control added to a region"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Region", "Books"), "new_control", "Sort", "button")

        with it("should write the control as a node of the slice under its region"):
            expect([child.rsplit(":", 1)[-1] for child in self.shop.slice_edges("controls", "Books")]).to(equal(["Book List.Books.Open", "Book List.Books.Sort"]))

        with it("should hold it under its region once the slice is read again"):
            region = self.shop.read_again().node("Region", "Books")
            expect([edge.child.name for edge in self.shop.graph.edges.from_parent("controls", region)]).to(equal(["Open", "Sort"]))

    with context("a screen taken out"):
        with before.all:
            self.shop = _SlicedShop()
            inspect.unwrap(type(self.shop.tool_node("Screen", "Book Details")).remove)(self.shop.tool_node("Screen", "Book Details"))

        with it("should take its node out of the slice"):
            expect([node["name"] for node in self.shop.slice_nodes("Screen")]).to(equal(["Book List"]))

    with context("a screen moved before another"):
        with before.all:
            self.shop = _SlicedShop()
            details = self.shop.tool_node("Screen", "Book Details")
            inspect.unwrap(type(details).move_before)(details, self.shop.tool_node("Screen", "Book List"))

        with it("should hold the screens in their new order once the slice is read again"):
            ux_map = self.shop.read_again().node("UxMap", "Shop")
            expect([edge.child.name for edge in self.shop.graph.edges.from_parent("screens", ux_map)]).to(equal(["Book Details", "Book List"]))

    with context("a screen renamed"):
        with before.all:
            self.shop = _SlicedShop()
            inspect.unwrap(type(self.shop.tool_node("Screen", "Book Details")).rename)(self.shop.tool_node("Screen", "Book Details"), "Book Page")

        with it("should write its new name in the slice"):
            expect([node["name"] for node in self.shop.slice_nodes("Screen")]).to(contain("Book Page"))

    with context("a screen's state set through its field"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "edit_field", "state", '{"page": "shelf"}')

        with it("should write the state among the screen's facts in the slice"):
            expect([node["facts"].get("state") for node in self.shop.slice_nodes("Screen") if node["name"] == "Book List"]).to(equal([{"page": "shelf"}]))

    with context("an interaction given example states"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Screen", "Book List"), "new_interaction", "pick a book", _PICKS, [_SHOWN], {"page": "book"})
            _tool(self.shop.tool_node("Screen", "Book List"), "set_interaction_example_states", "pick a book", {"row-1": {"page": "dune"}})

        with it("should write them among the interaction's facts in the slice"):
            expect([node["facts"].get("example_states") for node in self.shop.slice_nodes("Interaction")]).to(equal([{"row-1": {"page": "dune"}}]))

    with context("a story link added to a control"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Control", "Open"), "link", "shows", _BROWSE)

        with it("should write the control's shows edge to the story, named from the Stories practice's folder"):
            expect(self.shop.slice_edges("shows", "Open")).to(equal(["stories:Story:.context/story-map.md:Browse Book List"]))

    with context("a control added to a region, before a control there"):
        with before.all:
            self.shop = _SlicedShop()
            _tool(self.shop.tool_node("Region", "Books"), "new_control", "Search", "input", "shop/book-list/books/open")

        with it("should give each drawing the map with that control to draw"):
            formats = self.shop.graph.practices.named("ux").formats
            drawn = formats.drawn_in(self.shop.graph, [self.shop.root / _MAP_FILE])
            expect([control.name for screen in drawn.screens for region in screen.regions for control in region.controls]).to(contain("Search"))

        with it("should hold it, with its type, before that control once the slice is read again"):
            shop = self.shop.read_again()
            held = [edge.child for edge in self.shop.graph.edges.from_parent("controls", shop.node("Region", "Books"))]
            expect(held[0].get_fact("control_type")).to(equal("input"))
            expect([each.name for each in held]).to(equal(["Search", "Open"]))

    with context("a region moved to another screen"):
        with before.all:
            self.shop = _SlicedShop()

            _tool(self.shop.tool_node("Region", "Books"), "move_under", "shop/book-details")

        with it("should write it, and the control it holds, under that screen in the slice"):
            expect([node["node_id"].split(":", 3)[-1] for kind in ("Region", "Control") for node in self.shop.slice_nodes(kind)]).to(
                equal(["Book Details.Books", "Book Details.Books.Open"]))

        with it("should keep both on the graph at their paths under that screen once the slice is read again"):
            shop = self.shop.read_again()
            expect([shop.node("Region", "Books").path, shop.node("Control", "Open").path]).to(equal(["shop/book-details/books", "shop/book-details/books/open"]))

    with context("a transition added to the map with the screens it joins"):
        with before.all:
            self.shop = _SlicedShop()
            inspect.unwrap(JsonUxMap.new_transition)(self.shop.tool_node("UxMap", "Shop"), "Open Details", "open",
                                                     from_screen="shop/book-list", to_screen="shop/book-details")

        with it("should join it to both screens on the graph, as a read of the slice again does"):
            joined = [("from", "shop/book-list"), ("to", "shop/book-details")]
            expect((self.shop.joined("Open Details"), self.shop.read_again().joined("Open Details"))).to(equal((joined, joined)))

    with context("the map's context renamed"):
        with before.all:
            self.shop = _SlicedShop()
            self.shop.tool_node("UxContext", "context").rename("Shop Notes")

        with it("should hold its new name on the graph, as a read of the slice again does"):
            renamed = [("shop/shop-notes", ["Cart opens from every screen"], ["Tabs share chrome"])]
            expect((self.shop.context_held, self.shop.read_again().context_held)).to(equal((renamed, renamed)))

    with context("the map's context removed"):
        with before.all:
            self.shop = _SlicedShop()
            self.shop.tool_node("UxContext", "context").remove()

        with it("should hold no note or invariant on the graph, as a read of the slice again does"):
            emptied = [("shop/context", [], [])]
            expect((self.shop.context_held, self.shop.read_again().context_held)).to(equal((emptied, emptied)))
