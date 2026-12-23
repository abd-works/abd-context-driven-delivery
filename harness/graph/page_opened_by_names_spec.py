"""The Graph app's page on the graph the node tools edit: it opens on names alone, at each window focus again, a branch
or a source it shows reads the files of that node, and an edit leaves what was opened open (card 33c0429ed024)."""

from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.graph import names_in_text

CARD, CART, LEDGER, STYLE = "shop/.context/shop-model.md", "shop/cart.py", "shop/ledger.py", "shop/page.css"
STORIES = "story_tests/sell-books/fill-cart/add_book_story.test.md"
FILES = {
    CARD: "# shop\n\n## Cart\n\nWhat a shopper buys.\n\n------\n----\n+ add(title: str): None\n\n## Ledger\n\nKeeps each.\n\n------\n----\n+ record(title: str): None\n\n## Receipt\n\nWhat a shopper is given.\n\n------\n----\n+ total: int\n",
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    CART: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    LEDGER: "class Ledger:\n    def record(self, title: str) -> None:\n        self.noted(title)\n\n    def noted(self, title: str) -> None:\n        self.title = title\n",
    "store/till.py": "class Till:\n    def ring(self) -> None:\n        self.rang = True\n",
    "store/old.py": "class Old:\n    pass\n",
    "store/shelf.py": "class Shelf:\n    def put(self, title: str) -> None:\n        self.title = title\n",
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n",
    STORIES: "# Add Book\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n",
}


class _Page:
    """The Graph app's page opened on a bookshop, and the files each call it makes reads."""

    def __init__(self) -> None:
        self.project = EditedProject(FILES, is_read=False)
        # The files each build of the graph read since the page was made.
        self.read: list[str] = []
        self.opened()

    @contextmanager
    def _reading(self) -> Iterator[None]:
        build, root = self.project.graph.build, Path(self.project.root).resolve()
        run = build.run

        def kept(task, *others, **named):
            self.read += [path.relative_to(root).as_posix() for path in self.project.graph.scope.edited_files or []]
            return run(task, *others, **named)

        with patch.object(build, "run", side_effect=kept):
            yield

    def asked(self, tool: str, **arguments: Any) -> Any:
        with self._reading():
            return self.project.call(tool, **arguments)

    def opened(self) -> None:
        """Make the calls the page makes as it opens, and as a person comes back to it; keep the trees."""
        self.asked("graph.load_practice_roots")
        self.asked("graph.inventory")
        self.asked("graph.filter_choices", practices=[], node_types=[])
        self.trees = {each["node"]["node_id"].split(":")[0]: each for each in self.asked("graph.explorer_trees", filter={})}

    def write(self, file: str, text: str) -> None:
        (self.project.root / file).write_text(text, encoding="utf-8", newline="\n")

    def id_of(self, node_type: str, path: str) -> str:
        return next(node.node_id for practice in self.project.graph.practices.opened.values() for node in practice.reading.in_graph.nodes_at_path(path) if node.type == node_type)

    def branch(self, node_type: str, path: str) -> dict[str, Any]:
        return self.asked("graph.explorer_branch", node_id=self.id_of(node_type, path), filter={})

    def line_of(self, path: str) -> int:
        """The line the class at path is written on, as the graph holds it."""
        return next(node.source.start_line for node in self.project.graph.practices.named("clean_engineering").reading.in_graph.nodes_at_path(path))

    def classes(self) -> dict[str, str]:
        """The file of each class the graph names, by the class's name."""
        return {node_id.rpartition(":")[2]: file for node_id, file in self.nodes("OoadClass").items()}

    def nodes(self, *types: str) -> dict[str, str]:
        """The file of each node of types graph.return_nodes answers, by its id."""
        found = self.project.call("graph.return_nodes", filter={"types": list(types)})
        return {each["node"]["node_id"]: each["node"]["source"]["file"] for each in found}


@contextmanager
def _unsearched(name: str) -> Iterator[None]:
    """Have the system refuse each read of the text of the file called name, as of one another program holds."""
    text_of = names_in_text._text_of

    def refused(file: Path) -> str:
        if file.name == name:
            raise PermissionError("another program holds it")
        return text_of(file)

    with patch.object(names_in_text, "_text_of", refused):
        yield


def _names(entry: dict[str, Any]) -> list[str]:
    return [child["node"]["name"] for child in entry["children"]]


_CODE = {CART, LEDGER, CARD, "store/shelf.py"}
_STORY = "sell-books/fill-cart/add-book"

with description("the Graph app's page opened on a project") as self:
    with before.all:
        with patch.object(names_in_text, "bytes_on_disk", side_effect=names_in_text.bytes_on_disk) as searched:
            self.page = _Page()
            self.times_searched = searched.call_count
        self.read_to_open = set(self.page.read)
        self.page.read.clear()

    with after.all:
        projects_closed()

    with it("should show each practice's names, having read no code and no scenarios"):
        expect(_CODE.union({STORIES}).intersection(self.read_to_open)).to(be_empty)
        expect([_names(self.page.trees["stories"]), _names(self.page.trees["stories"]["children"][0])]).to(equal([["Story Map"], ["Sell Books"]]))

    with it("should show every epic, sub-epic and story of the story map in its trees, each holding what is below it, having read no scenarios"):
        sell_books = self.page.trees["stories"]["children"][0]["children"][0]
        fill_cart = sell_books["children"][0]
        add_book = fill_cart["children"][0]
        held = [(entry["node"]["name"], entry["children_left_out"], len(entry["children"])) for entry in (sell_books, fill_cart, add_book)]
        expect((held, STORIES in self.read_to_open)).to(equal(([("Sell Books", 0, 1), ("Fill Cart", 0, 1), ("Add Book", 1, 0)], False)))

    with it("should show a folder of code as one to open, having searched no file for the names of its classes"):
        shop = next(child for child in self.page.trees["clean_engineering"]["children"] if child["node"]["name"] == "shop")
        expect((shop["is_unread"], shop["children_left_out"], self.times_searched)).to(equal((True, 1, 0)))

    with it("should find a class by its name in a folder nobody opened, having read no code"):
        self.page.read.clear()
        trees = self.page.asked("graph.explorer_trees", filter={"types": ["OoadClass"], "name": "Shelf"})
        expect([(child["node"]["name"], child["children_left_out"]) for tree in trees for child in tree["children"]]).to(equal([("store", 1)]))
        expect(self.page.read).to(be_empty)

    with it("should read no file as a person comes back to it, after a file no practice reads changed"):
        self.page.write(STYLE, "a { color: red }\n")
        self.page.opened()
        expect(self.page.read).to(be_empty)

    with it("should show no folder of code as the way to a story, once the tree is kept to stories"):
        trees = self.page.asked("graph.explorer_trees", filter={"types": ["Story"]})
        expect([inside["node"]["name"] for tree in trees for child in tree["children"] for inside in child["children"]]).to(equal(["Sell Books"]))

    with it("should show the source of a story and of a folder of code, having read no other file for either"):
        story = self.page.asked("graph.source", node_id=self.page.id_of("Story", _STORY))
        shop = self.page.asked("graph.source", node_id=self.page.id_of("Module", "shop"))
        expect((story["text"].strip(), shop["node"]["name"], self.page.read)).to(equal(("### (S) Shopper --> Add Book", "shop", [])))

    with it("should show an opened story's scenarios, having read that story's file alone"):
        story = self.page.branch("Story", "sell-books/fill-cart/add-book")
        expect((_names(story), self.page.read)).to(equal((["Add one book"], [STORIES])))


with description("a folder of code a person opened on the Graph app's page") as self:
    with before.all:
        self.page = _Page()
        self.page.read.clear()
        self.shop = self.page.branch("Module", "shop")
        self.read_to_show = list(self.page.read)
        self.held = self.page.nodes("OoadClass")

    with after.all:
        projects_closed()

    with it("should show its classes and the class only its model document cards, each as one to open, having read no file"):
        expect([(child["node"]["name"], child["is_unread"], child["children_left_out"]) for child in self.shop["children"]]).to(equal([("Cart", True, 1), ("Ledger", True, 1), ("Receipt", True, 1)]))
        expect(self.read_to_show).to(be_empty)

    with context("with one of its classes opened"):
        with before.all:
            self.page.read.clear()
            self.cart = self.page.branch("OoadClass", "shop/cart")

        with it("should show that class's members, having read its own file and the model document that cards it"):
            expect(_names(self.cart)).to(contain("add"))
            expect(set(self.page.read)).to(equal({CART, CARD}))

        with it("should keep the id and the file of every class"):
            expect(self.page.nodes("OoadClass")).to(equal(self.held))
            expect(sorted(self.held.values())).to(equal([CARD, CART, LEDGER, "store/old.py", "store/shelf.py", "store/till.py"]))

    with context("with another of its classes opened"):
        with before.all:
            self.page.branch("OoadClass", "shop/ledger")

        with it("should answer a member's source with the members its lines reach, and no other the graph holds"):
            source = self.page.asked("graph.source", node_id=self.page.id_of("Operation", "shop/ledger/record"))
            expect([member["node"]["name"] for member in source["members"]]).to(equal(["noted"]))

    with context("after a tool edited one of its classes"):
        with before.all:
            self.page.project.call("ooad-class.edit_description", file=CARD, read_path="shop/ledger", description="Keeps every sale.")
            self.page.read.clear()
            self.page.opened()

        with it("should keep them all, with the same ids and files, and read nothing as a person comes back"):
            expect((self.page.nodes("OoadClass"), self.page.read)).to(equal((self.held, [])))

    with context("after one of its files changed"):
        with before.all:
            self.page.read.clear()
            self.page.write(CART, FILES[CART] + "\n    def empty(self) -> None:\n        self.title = ''\n")
            self.page.opened()

        with it("should show what that file says now, having read it alone"):
            expect(set(self.page.read)).to(equal({CART}))
            expect(list(self.page.nodes("Operation"))).to(contain(f"clean_engineering:Operation:{CART}:empty:Cart"))

    with context("after files nobody opened were written, added and deleted"):
        with before.all:
            self.page.read.clear()
            self.page.write("store/till.py", "# Rings up each sale.\n\n" + FILES["store/till.py"])
            (self.page.project.root / "store/old.py").unlink()
            self.page.write("store/shelf.py", '"""\nclass Shelf:\n"""\n\n\nclass Rack:\n    pass\n')
            self.page.write("shop/receipt.py", "class Receipt:\n    total = 0\n")
            self.page.opened()
            self.classes = self.page.classes()

        with it("should show the classes they declare now, a class no longer only carded at its code, having read none"):
            expect(self.classes).to(equal({"Cart": CART, "Ledger": LEDGER, "Receipt": "shop/receipt.py", "Rack": "store/shelf.py", "Till": "store/till.py"}))
            expect(self.page.read).to(be_empty)

        with it("should hold a class whose line alone moved at its line now"):
            expect(self.page.line_of("store/till")).to(equal(3))

    with context("after files nobody opened changed, the names of one of which cannot be listed"):
        with before.all:
            self.told: list[str] = []
            self.page.project.graph.failures_told.names_not_listed = lambda files: self.told.extend(files)
            self.page.write("shop/receipt.py", "class Bill:\n    total = 0\n")
            self.page.write("store/till.py", "class Drawer:\n    pass\n")
            self.page.read.clear()
            with _unsearched("receipt.py"):
                self.page.opened()
                self.page.opened()
            self.meanwhile = self.page.classes()
            self.page.opened()

        with it("should show the classes the others declare now"):
            expect((self.meanwhile.get("Drawer"), "Till" in self.meanwhile)).to(equal(("store/till.py", False)))

        with it("should tell once which file it is, and why"):
            expect(self.told).to(equal(["shop/receipt.py: PermissionError: another program holds it"]))

        with it("should show the class it declares once it can be listed, the one it declared before only carded again"):
            expect([self.page.classes().get(name) for name in ("Bill", "Receipt")]).to(equal(["shop/receipt.py", CARD]))

    with context("after the graph was opened by its names again"):
        with before.all:
            self.before = self.page.classes()
            self.page.project.graph.reads.open_names(self.page.project.graph.scope.folder)
            self.page.opened()

        with it("should list them again"):
            expect(self.page.classes()).to(equal(self.before))


with description("the names of a graph opened on one folder of a project, whose folder above has a model document") as self:
    with before.all:
        with patch.dict(FILES, {".context/bookshop-model.md": "# bookshop\n\n## Bookshop\n\nSells books.\n\n------\n----\n+ open(): None\n"}):
            self.page = _Page()
        self.told: list[str] = []
        graph = self.page.project.graph
        graph.failures_told.names_not_listed = lambda files: self.told.extend(files)
        graph.reads.open_names(self.page.project.root / "shop")
        self.page.asked("graph.explorer_trees", filter={"types": ["OoadClass"], "name": "Cart"})

    with after.all:
        projects_closed()

    with it("should list each class of the folder"):
        expect(self.page.classes()).to(equal({"Cart": "cart.py", "Ledger": "ledger.py", "Receipt": ".context/shop-model.md"}))

    with it("should tell of no file whose names cannot be listed"):
        expect(self.told).to(be_empty)


def _unread_links(entry: dict[str, Any]) -> list[tuple[str, bool]]:
    """The name of each entry below entry, with whether a file not read yet may hold the other end of one of its links."""
    return [(child["node"]["name"], child["has_unread_links"]) for child in entry["children"]]


with description("whether a file nobody opened may hold the other end of a node's links (ExplorerEntry.has_unread_links)") as self:
    with before.all:
        self.page = _Page()
        self.shop = self.page.branch("Module", "shop")

    with after.all:
        projects_closed()

    with it("should be so of each class of a folder, and of the folder, in the trees too"):
        expect(_unread_links(self.shop)).to(equal([("Cart", True), ("Ledger", True), ("Receipt", True)]))
        expect(("shop", True) in _unread_links(self.page.trees["clean_engineering"])).to(equal(True))

    with it("should never be so of a story, a scenario or a step"):
        story = self.page.branch("Story", _STORY)
        steps = self.page.branch("Scenario", f"{_STORY}/add-one-book")
        expect([story["has_unread_links"], *(unread for _name, unread in [*_unread_links(story), *_unread_links(steps)])]).to(equal([False] * 5))

    with context("once every file that could hold one is read"):
        with before.all:
            self.page.branch("Story", _STORY)
            self.page.branch("Package", "store")
            for path in ("shop/cart", "shop/ledger", "store/old", "store/till", "store/shelf"):
                self.cart = self.page.branch("OoadClass", path)

        with it("should be so no longer"):
            expect(self.cart["has_unread_links"]).to(equal(False))

    with context("on a graph read whole"):
        with before.all:
            read = EditedProject(FILES)
            cart = next(node for node in read.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass") if node.name == "Cart")
            self.whole = read.call("graph.explorer_branch", node_id=cart.node_id, filter={})

        with it("should never be so"):
            expect(self.whole["has_unread_links"]).to(equal(False))


BASKET = "shop/basket.py"
_BASKET_TEXT = (
    "from shop.cart import Cart\nfrom store.shelf import Shelf\n\n\n"
    "class Basket(Cart):\n    def __init__(self) -> None:\n        self._shelf = Shelf()\n\n"
    "    def taken(self, shelf: Shelf) -> None:\n        self._shelf.put('Emma')\n"
)


def _class_links(project: EditedProject, name: str) -> set[tuple[str, str]]:
    """Each kind of link the class called name has to another class, with that class's name."""
    in_graph = project.graph.practices.named("clean_engineering").reading.in_graph
    cls = next(node for node in in_graph.nodes("OoadClass") if node.name == name)
    return {(edge.kind, edge.child.name) for edge in in_graph.edge_index.of() if edge.parent is cls and edge.child.type == "OoadClass"}


with description("the links of a class to the classes its own file names, in files nobody opened") as self:
    with before.all:
        with patch.dict(FILES, {BASKET: _BASKET_TEXT}):
            self.links_read_whole = _class_links(EditedProject(FILES), "Basket")
            self.page = _Page()
        self.page.read.clear()
        self.page.branch("Module", "shop")
        self.page.branch("OoadClass", "shop/basket")
        self.read_to_show = set(self.page.read)
        self.links = _class_links(self.page.project, "Basket")

    with after.all:
        projects_closed()

    with it("should be those a graph read whole holds, its base and the class it holds among them, having opened neither file"):
        expect(self.links).to(equal(self.links_read_whole))
        expect({child for _kind, child in self.links}).to(equal({"Cart", "Shelf"}))
        expect(self.read_to_show).to(equal({BASKET}))

    with context("once the other file is opened"):
        with before.all:
            self.page.branch("OoadClass", "store/shelf")

        with it("should be the same, the call of that class's member beside them"):
            expect(_class_links(self.page.project, "Basket")).to(equal(self.links_read_whole))
            invokes = self.page.project.graph.practices.named("clean_engineering").reading.in_graph.edge_index.of("invokes")
            expect([(edge.parent.name, edge.child.name) for edge in invokes if edge.parent.source.file == BASKET]).to(contain(("taken", "put")))
