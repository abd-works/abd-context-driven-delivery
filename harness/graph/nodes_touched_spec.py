"""The nodes a change touched, kept for each reader since it last took them (card 2f5349326f11)."""

from types import SimpleNamespace

from expects import be_empty, be_false, be_none, be_true, equal, expect
from mamba import before, context, description, it

from harness.graph import nodes_touched
from harness.graph.nodes_touched import NodesTouched

_TREE, _ORDER = "tree", "order"


def _names(touched: dict) -> list[str]:
    return [node.name for node in touched.values()]


with description("the nodes a change touched"):
    with before.each:
        self.touched = NodesTouched()
        self.cart, self.line = SimpleNamespace(name="Cart"), SimpleNamespace(name="Line")

    with it("should have a reader that never asked read every node"):
        expect(self.touched.take(_TREE)).to(be_none)

    with it("should note none while no reader asked, as a whole read does"):
        self.touched.note(self.cart)
        expect(self.touched.is_followed).to(be_false)

    with context("since a reader took them"):
        with before.each:
            self.touched.take(_TREE)

        with it("should give it each node touched since, once, the first touched first"):
            for node in (self.line, self.cart, self.line):
                self.touched.note(node)
            expect(_names(self.touched.take(_TREE))).to(equal(["Line", "Cart"]))

        with it("should give it none of them again"):
            self.touched.note(self.cart)
            self.touched.take(_TREE)
            expect(self.touched.take(_TREE)).to(be_empty)

        with it("should keep for another reader those that one took"):
            self.touched.take(_ORDER)
            self.touched.note(self.cart)
            self.touched.take(_TREE)
            expect(_names(self.touched.take(_ORDER))).to(equal(["Cart"]))

        with it("should have it read every node once the practice let go of them all"):
            self.touched.forget()
            expect(self.touched.take(_TREE)).to(be_none)

        with it("should go on telling it of nodes after that"):
            self.touched.forget()
            self.touched.take(_TREE)
            expect(self.touched.is_followed).to(be_true)

    with context("since a reader took them, more than it looks at one by one"):
        with before.each:
            self.held = nodes_touched._TOUCHED_AT_MOST
            nodes_touched._TOUCHED_AT_MOST = 1
            self.touched.take(_TREE)
            self.touched.note(self.cart)
            self.touched.note(self.line)
            nodes_touched._TOUCHED_AT_MOST = self.held

        with it("should have that reader read every node"):
            expect(self.touched.take(_TREE)).to(be_none)
