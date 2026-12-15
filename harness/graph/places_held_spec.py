"""The place of each node of a practice kept from one refresh to the next (*PlacesHeld*), and the nodes a rule over the
whole working copy found a violation on (*ViolatedOverAll*), each looking again only at the nodes touched since (card
2f5349326f11)."""

import shutil
from pathlib import Path

from expects import be_empty, equal, expect, have_length
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.location import Location
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "export class Cart {\n  total() { return 1; }\n}\n"


def _places(graph: Graph) -> dict:
    in_graph = graph.practices.opened["clean_engineering"].reading.in_graph
    return {id(node): (node.source.file, node.source.start_line, node.source.end_line) for node in in_graph.nodes()}


with description("the places a practice's nodes hold"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="places-"))
        (self.root / "src").mkdir()
        self.cart = self.root / "src" / "cart.ts"
        self.cart.write_text(_CART, encoding="utf-8")
        (self.root / "src" / "till.ts").write_text("export class Till {\n  ring() { return 2; }\n}\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.kept_in = self.root / "kept"
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        self.places = self.graph.practices.opened["clean_engineering"].reading.in_graph.places
        self.places.before()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should name no node touched while none was"):
        expect(self.places.touched_since()).to(be_empty)

    with it("should name a node placed a line lower, and no other"):
        cart = next(node for node in self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass") if node.name == "Cart")
        cart.place(Location(cart.source.file, 2, 4))
        expect([node.name for node in self.places.touched_since()]).to(equal(["Cart"]))

    with context("after a file was read again a line lower"):
        with before.each:
            self.cart.write_text("// the shop's cart\n" + _CART, encoding="utf-8")
            self.graph.refresh([str(self.cart)])

        with it("should hold each node's place as it is now, and no node gone"):
            expect(dict(self.places.before())).to(equal(_places(self.graph)))


with description("the nodes a rule over the whole working copy found a violation on"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="over-all-"))
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = Graph()
        self.graph.kept_in = self.root / "kept"
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"])
        self.in_graph = self.graph.practices.opened["clean_engineering"].reading.in_graph

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be each node holding one, once asked and again"):
        self.in_graph.violated_over_all.nodes()
        for node in self.in_graph.nodes("OoadClass"):
            node.forget_rules()
        holding = [node for node in self.in_graph.nodes() if node.holds_violation_over_all]
        expect(self.in_graph.violated_over_all.nodes()).to(have_length(len(holding)))
