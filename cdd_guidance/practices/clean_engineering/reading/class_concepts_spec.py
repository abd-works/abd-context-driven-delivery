"""Clean Engineering's reading of a class's concepts into the graph: each concept a class card or code's `concept:`
comments name is a node under its class, at the line that names it, grouping the members that serve it. The members stay
the class's own, with the nodes and edges they had, and the concepts come back the same from a saved graph."""

from expects import be_none, equal, expect
from mamba import before, description, it

from harness.graph.graph import Graph
from harness.graph.load_scope import LoadScope
from harness.graph.rule_fixture import RuleFixture
from harness.graph.saved_graph import SavedGraph

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

# The bookshop's Cart, written in its model document: its id first, under no concept, then its lines under Lines and
# its price under Price.
_MODEL = {
    "shop/.context/shop-model.md": (
        "# shop\n"
        "\n"
        "## **Cart** <<Entity>>\n"
        "\n"
        "The Cart holds the lines a customer picks.\n"
        "\n"
        "+ Cart()\n"
        "------\n"
        "+ id: str\n"
        "\n"
        "// Lines\n"
        "+ << composition >> lines: Line[]\n"
        "+ addLine(book: Book): Line\n"
        "\n"
        "// Price\n"
        "+ total: int\n"
        "+ applyVoucher(code: str): int\n"
    ),
}

# The bookshop's Cart in Python, its concepts written as comments above the first field and the first operation of each.
_CODE = {
    "shop/cart.py": (
        "class Cart:\n"
        "    # concept: Lines\n"
        "    lines: list\n"
        "    # concept: Price\n"
        "    total: int\n"
        "\n"
        "    # concept: Lines\n"
        "    def add_line(self, book):\n"
        "        return book\n"
        "\n"
        "    # concept: Price\n"
        "    def apply_voucher(self, code):\n"
        "        return code\n"
    ),
}


def _concepts(graph: Graph, cart) -> list:
    """Each concept the class holds on graph, with the names of the members it groups."""
    return [(edge.child.name, [grouped.child.name for grouped in graph.edges.from_parent("groups", edge.child)])
            for edge in graph.edges.from_parent("concepts", cart)]


def _cart(practice):
    return next(node for node in practice.reading.in_graph.nodes("OoadClass") if node.name == "Cart")


with description("a class's concepts read into Clean Engineering's graph") as self:
    with description("from a model document whose card gathers Cart's members under two concepts"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, _MODEL)
            self.graph = self.fixture.practice.reading.graph
            self.cart = _cart(self.fixture.practice)

        with it("should hold the concepts Lines and Price under Cart, in that order, each grouping the members of its section"):
            expect(_concepts(self.graph, self.cart)).to(equal([("Lines", ["lines", "addLine"]), ("Price", ["total", "applyVoucher"])]))

        with it("should place each concept at the line of its heading"):
            lines = next(edge.child for edge in self.graph.edges.from_parent("concepts", self.cart) if edge.child.name == "Lines")
            expect(lines.source.start_line).to(equal(11))

        with it("should group no concept over the member written before the first"):
            grouped = [grouped.child.name for edge in self.graph.edges.from_parent("concepts", self.cart)
                       for grouped in self.graph.edges.from_parent("groups", edge.child)]
            expect("id" in grouped).to(equal(False))

        with it("should keep each grouped operation the class's own, under the node id it has without a concept"):
            owned = [edge.child.node_id for edge in self.graph.edges.from_parent("owns", self.cart)]
            expect("clean_engineering:Operation:shop/.context/shop-model.md:addLine:Cart" in owned).to(equal(True))

        with it("should keep the class as the owner of each grouped member"):
            add_line = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "addLine")
            expect(add_line.get_fact("owner")).to(equal("Cart"))

        with it("should save no concept among a member's facts"):
            add_line = next(node for node in self.fixture.practice.reading.in_graph.nodes("Operation") if node.name == "addLine")
            expect(add_line.get_fact("concept")).to(be_none)

        with it("should hold the same concepts once the graph is saved and read back"):
            restored = Graph()
            restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.graph).text))
            expect(_concepts(restored, _cart(restored.practices.named("clean_engineering")))).to(
                equal([("Lines", ["lines", "addLine"]), ("Price", ["total", "applyVoucher"])]))

    with description("from a model document, in a graph read back from its saved file"):
        with description("that another file of the project is read again into"):
            with before.all:
                # A validate's worker refreshes the files it checks on top of the nodes the saved graph kept, which are
                # plain nodes; the refresh reads every model document again and adds the classes no code declares.
                files = {**_MODEL, "shop/till.py": "class Till:\n    def ring(self):\n        return 1\n"}
                self.fixture = RuleFixture(CleanEngineering, files)
                self.restored = Graph()
                self.restored.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.fixture.practice.reading.graph).text))
                self.restored.scope = LoadScope(self.fixture.root)
                self.restored.practices.choose({self.restored.practices.named("clean_engineering"): self.fixture.root})
                self.restored.refresh(["shop/till.py"])

            with it("should still hold Cart's concepts, each grouping the members of its section"):
                expect(_concepts(self.restored, _cart(self.restored.practices.named("clean_engineering")))).to(
                    equal([("Lines", ["lines", "addLine"]), ("Price", ["total", "applyVoucher"])]))

    with description("from code whose comments name Cart's concepts above the first field and operation of each"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, _CODE)
            self.graph = self.fixture.practice.reading.graph
            self.cart = _cart(self.fixture.practice)

        with it("should hold each concept once, grouping its fields and its operations"):
            expect(_concepts(self.graph, self.cart)).to(equal([("Lines", ["lines", "add_line"]), ("Price", ["total", "apply_voucher"])]))
