"""What the DDD tree of the Knowledge Graph offers to create at its root: a new bounded context beside the top-level
ones, made by the node tool that adds a context after the last of them. The person, 2026-12-16: "we need to be able to
create top level nodes e.g. Story Map needs a create Epic, DDD a bounded context"."""

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import DOCUMENT, DomainOnGraph
from harness.installation.data_class import data_of

_DDD = {"practices": ["ddd"]}


def _root(shop: DomainOnGraph) -> dict:
    return data_of(shop.practice.reading.graph.explorer_trees(_DDD))[0]


with description("the DDD tree of the bookshop's domain model") as self:
    with before.all:
        self.shop = DomainOnGraph()
        self.root = _root(self.shop)

    with after.all:
        self.shop.removed()

    with it("should offer at the root a new Bounded Context, made after the last top-level context, Catalogue"):
        offered = [(each["label"], each["tool"], each["arguments"]) for each in self.root["creations"]]
        expect(offered).to(equal([("Bounded Context", "bounded-context.new_context_after", {"file": DOCUMENT, "read_path": "catalogue"})]))

    with it("should hold the new context at the top of the tree once the offered tool makes it"):
        creation = self.root["creations"][0]
        self.shop.edited(creation["arguments"]["read_path"], "new_context_after", "Shipping")
        expect([child["label"] for child in _root(self.shop)["children"]][-1:]).to(equal(["Shipping"]))
