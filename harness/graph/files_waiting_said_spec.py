"""What an answer says of the files a graph opened by names has not read, so none looks complete when it is not: who may
use a class, a measure those files may add to, a node asked for in one of them, and the files a page lists (card
300fb6bcbc31)."""

import json
from unittest.mock import patch

from expects import be_empty, be_none, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.graph import graph, graph_reads

CART, SHELF, DESK, TILL, BOOK = "shop/cart.py", "store/shelf.py", "desk/desk.py", "desk/till.py", "store/book.py"
FILES = {
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    "store/.context/module-context.md": "# Store\n\n## Purpose\n\nKeeps books.\n",
    "desk/.context/module-context.md": "# Desk\n\n## Purpose\n\nServes a shopper.\n",
    CART: "from store.shelf import Shelf\n\n\nclass Cart:\n    def __init__(self) -> None:\n        self._shelf = Shelf()\n\n    def add(self, title: str) -> str:\n        return self._shelf.put(title).title()\n",
    SHELF: "from store.book import Book\n\n\nclass Shelf:\n    def put(self, title: str) -> Book:\n        return Book(title)\n",
    BOOK: "class Book:\n    def __init__(self, name: str) -> None:\n        self._name = name\n\n    def title(self) -> str:\n        return self._name\n",
    DESK: "from shop.cart import Cart\n\n\nclass Desk:\n    def serve(self, cart: Cart) -> str:\n        return cart.add('Emma')\n",
    TILL: "class Till:\n    def ring(self, cart) -> str:\n        add = 2\n        return 'rung'\n",
    ".context/config.json": json.dumps({"code_measures": {}}),
}


class _Shop:
    """A shop of three modules, a desk using the shop's cart and the cart the store's shelf, on a graph opened by names."""

    def __init__(self) -> None:
        self.project = EditedProject(FILES, is_read=False)
        self.project.call("graph.load_practice_roots")
        self.project.graph.reads.list_every_name()

    def opened(self, node_type: str, file: str) -> dict:
        """The entry of the node of node_type read from file, opened as the page opens it."""
        in_graph = self.project.graph.practices.named("clean_engineering").reading.in_graph
        node = next(node for node in (*in_graph.nodes(node_type), *in_graph.named_only(node_type)) if node.source.file == file)
        return self.project.call("graph.explorer_branch", node_id=node.node_id, filter={})

    def nodes(self, **wanted) -> tuple[list[str], list[str]]:
        """The name of each node graph.return_nodes answers for the filter wanted, and what it says of files not read."""
        found = self.project.call("graph.return_nodes", filter=wanted)
        return sorted(each["node"]["name"] for each in found if not each["not_read"]), [each["not_read"] for each in found if each["not_read"]]


def _measure(entry: dict, name: str):
    return next((each["value"] for each in entry["metrics"] if each["name"] == name), "not shown")


with description("a class opened on a graph whose other files nobody read") as self:
    with before.all:
        self.shop = _Shop()
        self.cart = self.shop.opened("OoadClass", CART)

    with after.all:
        projects_closed()

    with it("should say how many files not read name it, and each of its members"):
        expect(self.cart["unread_files_naming_it"]).to(equal(1))
        expect({child["node"]["name"]: child["unread_files_naming_it"] for child in self.cart["children"] if child["node"]["type"] == "Operation"}).to(equal({"__init__": 1, "add": 1}))

    with it("should say the classes it depends on are not counted yet, its own methods being"):
        expect(_measure(self.cart, "classes_depended_on")).to(be_none)
        expect(_measure(self.cart, "method_count")).to(equal(2))

    with context("in a module other files import"):
        with it("should say the module's importers are not counted yet, and how many files not read import it"):
            shop = self.shop.opened("Module", "shop")
            expect((shop["unread_files_naming_it"], _measure(shop, "modules_importing"))).to(equal((1, None)))

    with context("once the files it reaches and those naming it are read"):
        with before.all:
            for file in (SHELF, BOOK, DESK):
                self.shop.opened("OoadClass", file)
            self.cart = self.shop.opened("OoadClass", CART)

        # Since bafe5c964 a read that runs no rules takes no code measure and leaves it to the next run of the rules
        # (card 9b39e3b56078), so the measure waits, and says so, where it was left off the class as if it had none.
        with it("should say the classes it depends on are not measured yet, and that no file not read names it"):
            expect((_measure(self.cart, "classes_depended_on"), self.cart["unread_files_naming_it"])).to(equal((None, 0)))

        with context("then once the rules run"):
            with before.all:
                self.shop.project.graph.practices.named("clean_engineering").reading.rules_about_to_run()
                self.cart = self.shop.opened("OoadClass", CART)

            with it("should count both classes it depends on"):
                expect(_measure(self.cart, "classes_depended_on")).to(equal(2))

        with it("should count the module importing its own"):
            in_graph = self.shop.project.graph.practices.named("clean_engineering").reading.in_graph
            shop = next(module for module in in_graph.nodes("Module") if module.source.file == "shop")
            expect((self.shop.opened("Module", "shop")["unread_files_naming_it"], shop.get_fact("importing_modules"))).to(equal((0, ["desk"])))


with description("nodes asked for by their file or their name, on a graph that has read no code (graph.return_nodes)") as self:
    with before.all:
        self.shop = _Shop()
        self.unnamed = self.shop.nodes(types=["Operation"])
        self.classes = self.shop.nodes(types=["OoadClass"], practice="clean_engineering")
        self.of_a_file = self.shop.nodes(types=["Operation"], paths=[CART])
        self.by_name = self.shop.nodes(types=["Operation"], name="put")
        with patch.object(graph, "FILES_OPENED_AT_ONCE", 1):
            self.of_a_folder, self.asked_again = (self.shop.nodes(types=["Operation"], paths=["desk"]) for _ in range(2))

    with after.all:
        projects_closed()

    with it("should be told to lie in files not read when neither a path nor a name is given"):
        expect(self.unnamed[0]).to(be_empty)
        expect(self.unnamed[1][0]).to(contain("5 files not read yet", CART, SHELF))

    with it("should be complete with nothing said, for a class, whose name the graph holds"):
        expect(self.classes).to(equal((["Book", "Cart", "Desk", "Shelf", "Till"], [])))

    with it("should be found in the file a path names, with nothing said of any other"):
        expect(self.of_a_file).to(equal((["__init__", "add"], [])))

    with it("should be found by name in the file that declares it, the files not read being told"):
        expect(self.by_name[0]).to(equal(["put"]))
        expect(self.by_name[1][0]).to(contain("3 files not read yet", BOOK))

    with it("should be, under a folder of more files than a call reads, those of the first files, then of the rest"):
        expect(self.of_a_folder[0]).to(equal(["serve"]))
        expect(self.of_a_folder[1][0]).to(contain(f"1 file not read yet: {TILL}"))
        expect(self.asked_again).to(equal((["ring", "serve"], [])))


with description("the files a page lists of which a call reads the first few (GraphReads.waiting_among)") as self:
    with before.all:
        self.shop = _Shop()
        self.files = [self.shop.project.root / file for file in (DESK, TILL, "shop/page.css")]
        with patch.object(graph_reads, "FILES_OPENED_AT_ONCE", 1):
            self.shop.project.graph.reads.current(files=self.files)

    with after.all:
        projects_closed()

    with it("should name the one not read yet, and none no practice reads"):
        expect([file.name for file in self.shop.project.graph.reads.waiting_among(self.files)]).to(equal(["till.py"]))
