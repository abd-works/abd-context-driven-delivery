"""DDD's reading of a domain model's class card into the graph: the building block saves the class's language as its
``description``, and holds each member the card writes, property and operation alike, and each concept they serve (the
`// Lines` section each sits in) as a node grouping them, so a view that shows the card, such as the story explorer's
class box, reads the class, its concepts and its members from the graph."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect  # noqa: E402
from mamba import before, description, it  # noqa: E402

from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from harness.graph.rule_fixture import RuleFixture  # noqa: E402

LANGUAGE = "A cart holds the lines a Customer picks."

_DOMAIN_MODEL = {
    ".context/domain-model.md": (
        "# Domain Model — Plans\n"
        "\n"
        "## Plans | custom\n"
        "\n"
        "### Cart\n"
        "\n"
        "#### Cart <<Aggregate Root>> <<Entity>>\n"
        "\n"
        f"{LANGUAGE}\n"
        "\n"
        "------\n"
        "// Cart\n"
        "+ cartId: CartId\n"
        "// Lines\n"
        "+ << composition >> lines: Line[]\n"
        "+ add(line: Line): Line\n"
    ),
}


def _members(graph, root) -> list:
    """The name of each member the root owns on graph."""
    return [edge.child.name for edge in graph.edges.from_parent("owns", root)]


def _concepts(graph, root) -> dict:
    """Each concept the root holds on graph, by its name, with the names of the members it groups."""
    return {edge.child.name: [grouped.child.name for grouped in graph.edges.from_parent("groups", edge.child)]
            for edge in graph.edges.from_parent("concepts", root)}


with description("a domain model's class card read into DDD's graph") as self:
    with before.all:
        self.fixture = RuleFixture(Ddd, _DOMAIN_MODEL)
        self.graph = self.fixture.practice.reading.graph
        self.cart = next(node for node in self.fixture.practice.reading.in_graph.nodes("EntityRoot") if node.name == "Cart")

    with it("should save the class's language as its building block's description"):
        expect(self.cart.get_fact("description")).to(equal(LANGUAGE))

    with it("should hold each member the card writes, properties and operations"):
        expect(_members(self.graph, self.cart)).to(equal(["cartId", "lines", "add"]))

    with it("should hold each concept the card writes, grouping the members of its section"):
        expect(_concepts(self.graph, self.cart)).to(equal({"Cart": ["cartId"], "Lines": ["lines", "add"]}))
