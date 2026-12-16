"""The nodes a filter by name and by the file they are written in answers, on a graph opened by names: it reads that file
alone, never every file whose text gives the name, and the root of a practice that comes only to say which files are not
read yet lists none of its children (card a4f1ebb9cc14: graph.return_nodes of the class Graph written in graph-model.md
read files across the repository for over 10 s and answered 117 KB, mostly BDD's root listing its 1,397 specs)."""

from expects import be_empty, be_false, contain, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

CARD_FILE, CART, TILL = "shop/.context/shop-model.md", "shop/cart.py", "store/till.py"
FILES = {
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    CARD_FILE: "# Shop Model\n\n## Classes\n\n## Cart\n\nHolds the books a shopper picked.\n\n+ Cart()\n------\n+ title: str\n----\n+ add(title: str): None\n",
    CART: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    # Its text gives the name Cart, so a filter by that name alone looks in it.
    TILL: "from shop.cart import Cart\n\n\nclass Till:\n    def charge(self, cart: Cart) -> None:\n        cart.add('receipt')\n",
}


with description("a filter of a class's name and the file it is written in, on a graph whose files nobody read") as self:
    with before.all:
        self.project = EditedProject(FILES, is_read=False)
        self.project.call("graph.load_practice_roots")
        self.project.graph.reads.list_every_name()
        self.found = self.project.call("graph.return_nodes", filter={"name": "Cart", "written_in": [CARD_FILE]})

    with after.all:
        projects_closed()

    with it("should answer the class written there"):
        expect([each["node"]["name"] for each in self.found if not each["not_read"]]).to(contain("Cart"))

    with it("should read no file the class is not written in, though its text gives the name"):
        expect(self.project.graph.reads.has_read(TILL)).to(be_false)

    with it("should say of no other file that it is not read yet"):
        expect([each["not_read"] for each in self.found if each["not_read"]]).to(be_empty)

    with context("beside one that asks, on another such graph, for an operation by a name no file gives"):
        with before.all:
            self.other = EditedProject(FILES, is_read=False)
            self.other.call("graph.load_practice_roots")
            self.other.graph.reads.list_every_name()
            self.told = [each for each in self.other.call("graph.return_nodes", filter={"name": "refund", "types": ["Operation"]}) if each["not_read"]]

        with it("should come with the root of each practice whose files may hold it"):
            expect(self.told).not_to(be_empty)

        with it("should list no children of a root that comes only to say which files are not read"):
            expect([each["children"] for each in self.told if each["children"]]).to(be_empty)
