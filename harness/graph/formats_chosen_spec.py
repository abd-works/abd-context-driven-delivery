"""The nodes a filter that chooses formats and names no path keeps, as the graph page's panel of formats asks, on a graph
opened by names: those written in a chosen format, and the way to files of one not read yet (card 300fb6bcbc31)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.graph.node_filter import Filter

CART, SHELF = "shop/cart.py", "store/shelf.py"
CARD = "# Shop Model\n\n## Classes\n\n## Cart\n\nHolds the books a shopper picked.\n\n+ Cart()\n------\n+ title: str\n----\n+ add(title: str): None\n"
FILES = {
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    "shop/.context/shop-model.md": CARD,
    CART: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    SHELF: "class Shelf:\n    def put(self, title: str) -> None:\n        self.title = title\n",
}


class _Shop:
    """A shop of a module with a card and a class model, and a store of code alone, on a graph opened by names."""

    def __init__(self, names_listed: bool = True) -> None:
        self.project = EditedProject(FILES, is_read=False)
        self.project.call("graph.load_practice_roots")
        if names_listed:
            self.project.graph.reads.list_every_name()
        self.in_graph = self.project.graph.practices.named("clean_engineering").reading.in_graph

    def modules(self, *formats: str) -> list[str]:
        """The modules Clean Engineering's tree shows when the formats are chosen."""
        trees = self.project.call("graph.explorer_trees", filter={"formats": list(formats), "practices": ["clean_engineering"]})
        return [child["label"] for tree in trees for child in tree["children"]]

    def classes(self, module: str, *formats: str) -> list[str]:
        """The classes the module's branch shows when the formats are chosen."""
        held = next(node for node in self.in_graph.nodes("Module") if node.source.file == module)
        branch = self.project.call("graph.explorer_branch", node_id=held.node_id, filter={"formats": list(formats)})
        return [child["node"]["name"] for child in branch["children"] if child["node"]["type"] == "OoadClass"]

    def keeps(self, name: str, *formats: str) -> bool:
        wanted = Filter(self.project.graph, {"formats": list(formats)})
        return any(wanted.matches(node) for node in self.in_graph.nodes("OoadClass") if node.name == name)


with description("a filter of formats alone, on a graph whose files nobody read") as self:
    with before.all:
        self.shop = _Shop()

    with after.all:
        projects_closed()

    with it("should show both modules for the code, as the way to their classes"):
        expect(self.shop.modules("code")).to(equal(["shop", "store"]))

    with it("should show the module with a card for markdown, and not the one whose files are all code"):
        expect(self.shop.modules("markdown")).to(equal(["shop"]))

    with it("should show no module for diagrams, none being drawn"):
        expect(self.shop.modules("diagram")).to(be_empty)

    with it("should show a class a class model cards, its files not read yet, for markdown"):
        expect(self.shop.classes("shop", "markdown")).to(equal(["Cart"]))

    with it("should count, for a name, only the files not read of the formats chosen"):
        found = self.shop.project.call("graph.return_nodes", filter={"name": "put", "types": ["Operation"], "formats": ["markdown"]})
        expect([each["node"]["name"] for each in found if not each["not_read"]]).to(be_empty)
        expect(" ".join(each["not_read"] for each in found)).not_to(contain(SHELF))

    with context("with the names its files give not listed yet, as a server just started holds them"):
        with before.all:
            self.unlisted = _Shop(names_listed=False)

        with it("should still show both modules for the code, as the way to their classes"):
            expect(self.unlisted.modules("code")).to(equal(["shop", "store"]))

    with context("once the code and the class model are read"):
        with before.all:
            for node in [*self.shop.in_graph.named_only("OoadClass")]:
                self.shop.project.call("graph.explorer_branch", node_id=node.node_id, filter={})

        with it("should keep a class written in both for either"):
            expect([self.shop.keeps("Cart", "code"), self.shop.keeps("Cart", "markdown"), self.shop.keeps("Cart", "diagram")]).to(equal([True, True, False]))

        with it("should keep a class of the code alone for the code only"):
            expect([self.shop.keeps("Shelf", "code"), self.shop.keeps("Shelf", "markdown")]).to(equal([True, False]))
