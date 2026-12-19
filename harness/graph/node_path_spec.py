"""A node's path: its local name, the kebab case of its name unique among its siblings, after the path of the node its
direct edge hangs it under, levels joined by slashes, worked out on demand from the graph's edges. A schema type says
when its nodes are named by their place instead (``named_by: place``), as a step is, and when they sit in a folder of
their parent (``path:``), as an increment sits in ``increments``. The path is an exact key: a node is found by it, and
two siblings of one local name are reported, never guessed between."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from harness.graph.saved_graph import SavedGraph

_MAP = (
    "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n### (S) Customer --> Cancel Order\n"
    "## (E) Ship Orders\n### (S) Clerk --> Pack Order\n"
)
_SCENARIOS = (
    "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n#### Scenario: Order one book\n\n"
    "*Given* a Customer with an empty basket\n*When* the Customer places an order for one book\n*Then* the order holds one line\n"
)
_THIN_SLICE = "# Thin slicing\n\n## Increments\n\n### Increment 1: Maybe Later\n\n**Stories in this increment:**\n\n- *Place Order*\n"
_FILES = {
    ".context/story-map.md": _MAP,
    ".context/thin-slice.md": _THIN_SLICE,
    "story_tests/sell-books/take-orders/take_orders_story.test.md": _SCENARIOS,
}
# Two stories of one sub-epic whose names differ only in case: one local name, so one path for both.
_TWINS = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n### (S) Customer --> place order\n"


def _named(in_graph, type: str, name: str):
    return next(node for node in in_graph.nodes(type) if node.name == name)


def _steps(in_graph):
    return [node for node in in_graph.nodes() if node.type in ("Given", "When", "Then")]


with description("a node's path"):
    with before.all:
        self.in_graph = RuleFixture(Stories, _FILES).practice.reading.in_graph

    with context("of an epic"):
        with it("should be its local name, since it sits under the practice's root"):
            expect(_named(self.in_graph, "Epic", "Sell Books").path).to(equal("sell-books"))

    with context("of a story"):
        with it("should go through every epic and sub-epic above it"):
            expect(_named(self.in_graph, "Story", "Place Order").path).to(equal("sell-books/take-orders/place-order"))

        with it("should have the kebab case of its name as its local name"):
            expect(_named(self.in_graph, "Story", "Cancel Order").local_name).to(equal("cancel-order"))

        # Card 4d716955f33b: a rename keeps the path the graph gives the node under its new name, which the change log's
        # paths follow.
        with it("should be named under the same sub-epic by the kebab case of a new name"):
            expect(_named(self.in_graph, "Story", "Cancel Order").path_named("Refund Order")).to(equal("sell-books/take-orders/refund-order"))

    with context("of a scenario in the scenarios file of its sub-epic's folder"):
        with it("should go through the epics its story sits under on the map, the folder the file is in"):
            expect(_named(self.in_graph, "Scenario", "Order one book").path).to(equal("sell-books/take-orders/place-order/order-one-book"))

    with context("of a step"):
        with before.all:
            self.scenario = _named(self.in_graph, "Scenario", "Order one book")

        with it("should name the step by its place in its scenario, not by its words"):
            expect([step.local_name for step in _steps(self.in_graph)]).to(equal(["step-1", "step-2", "step-3"]))

        with it("should follow its scenario's path"):
            expect(_steps(self.in_graph)[1].path).to(equal(f"{self.scenario.path}/step-2"))

        with it("should keep its path under new words, since its place names it"):
            expect(_steps(self.in_graph)[1].path_named("When the Customer pays")).to(equal(f"{self.scenario.path}/step-2"))

    with context("of an increment"):
        with it("should sit in the increments folder of the practice's root, beside the epics"):
            expect(_named(self.in_graph, "Increment", "Maybe Later").path).to(equal("increments/maybe-later"))

        with it("should stay in the increments folder under a new name"):
            expect(_named(self.in_graph, "Increment", "Maybe Later").path_named("First Slice")).to(equal("increments/first-slice"))

    with context("looked up"):
        with it("should find the node the path names"):
            expect(self.in_graph.node_at_path("sell-books/take-orders/place-order")).to(equal(_named(self.in_graph, "Story", "Place Order")))

        with it("should find a step by its place"):
            scenario = _named(self.in_graph, "Scenario", "Order one book")
            expect(self.in_graph.node_at_path(f"{scenario.path}/step-2").name).to(equal("when the Customer places an order for one book"))

        with it("should find no node for a path nobody holds"):
            expect(self.in_graph.node_at_path("sell-books/take-orders/refund-order")).to(be_none)

        with it("should report no path two nodes of one file share"):
            expect(self.in_graph.duplicate_paths()).to(equal({}))

    with context("on a graph saved and read back"):
        with before.all:
            graph = Graph()
            graph.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.in_graph.graph).text))
            self.restored = graph.practices.named("stories").reading.in_graph

        with it("should name a step by its place, as the schema says, though the node is no parsed step"):
            scenario = _named(self.in_graph, "Scenario", "Order one book")
            expect(self.restored.node_at_path(f"{scenario.path}/step-3")).not_to(be_none)

        with it("should keep the increment in its folder"):
            expect(self.restored.node_at_path("increments/maybe-later")).not_to(be_none)

    with context("of two siblings of one local name"):
        with before.all:
            self.twins = RuleFixture(Stories, {".context/story-map.md": _TWINS}).practice.reading.in_graph

        with it("should be reported with both nodes"):
            expect({path: [node.name for node in nodes] for path, nodes in self.twins.duplicate_paths().items()}).to(equal(
                {"sell-books/take-orders/place-order": ["Place Order", "place order"]}
            ))

        with it("should find neither node by it, never guessing between them"):
            expect(self.twins.node_at_path("sell-books/take-orders/place-order")).to(be_none)

    # A path is kept once worked out, so these read every path before the change, as a view would have.
    with context("of a story whose sub-epic is renamed after its path was read"):
        with before.all:
            self.renamed = RuleFixture(Stories, _FILES).practice.reading.in_graph
            self.story = _named(self.renamed, "Story", "Place Order")
            self.old_path = self.story.path
            self.renamed.node_at_path(self.old_path)
            _named(self.renamed, "SubEpic", "Take Orders").name = "Take Bookings"

        with it("should go through the sub-epic's new name"):
            expect(self.story.path).to(equal("sell-books/take-bookings/place-order"))

        with it("should be found at its new path"):
            expect(self.renamed.node_at_path("sell-books/take-bookings/place-order")).to(equal(self.story))

        with it("should be found no longer at its old path"):
            expect(self.renamed.node_at_path(self.old_path)).to(be_none)

    # Card bb1570d6fada: a refresh drops the edge from a module to each class of the file it reads again, and each class
    # after it among the module's classes had its path, and every member's under it, forgotten and worked out again,
    # though a class is named by its name: 6,076 nodes, 0.2 s of the first body changed after a start.
    with context("of a story after the story before it under its sub-epic was let go of, its path read"):
        with before.all:
            self.dropped = RuleFixture(Stories, _FILES).practice.reading.in_graph
            self.story = _named(self.dropped, "Story", "Cancel Order")
            self.story.path
            self.dropped.edge_index.drop_touching([_named(self.dropped, "Story", "Place Order")])

        with it("should keep the path it had, since a story is named by its name"):
            expect(self.story.path_kept).to(equal("sell-books/take-orders/cancel-order"))

    with context("of a step after the step before it was let go of, its path read"):
        with before.all:
            self.dropped = RuleFixture(Stories, _FILES).practice.reading.in_graph
            first, self.step = _steps(self.dropped)[:2]
            self.step.path
            self.dropped.edge_index.drop_touching([first])

        with it("should take the place it moved to, since a step is named by its place"):
            expect(self.step.path.rsplit("/", 1)[1]).to(equal("step-1"))

    with context("of a story moved under another sub-epic after its path was read"):
        with before.all:
            self.moved = RuleFixture(Stories, _FILES).practice.reading.in_graph
            self.story = _named(self.moved, "Story", "Place Order")
            self.scenario = _named(self.moved, "Scenario", "Order one book")
            self.scenario.path
            kind = self.moved.graph.edges.direct_edge(self.story).kind
            self.moved.edge_index.move_before(kind, self.story, _named(self.moved, "Story", "Pack Order"))

        with it("should go through the sub-epic it moved under"):
            expect(self.story.path).to(equal("sell-books/ship-orders/place-order"))

        with it("should take the scenarios under it along"):
            expect(self.scenario.path).to(equal("sell-books/ship-orders/place-order/order-one-book"))
