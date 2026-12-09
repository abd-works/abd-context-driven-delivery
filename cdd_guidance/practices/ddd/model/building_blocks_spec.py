"""A DDD building block's edits refused before any line is written: an edit no file of the block can hold, such as a
description of a block no card holds, or a new member of a block the graph reads from its code."""

from expects import equal, expect, raise_error
from mamba import before, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.graph.rule_fixture import RuleFixture

# An aggregate code declares, with no domain model holding a card of any of its classes.
_CART = {
    "src/.context/bounded-context.md": "# Sales\n",
    "src/cart/cart.ts": "export class Cart {\n  total() { return 1; }\n}\n",
    "src/cart/cart_repository.ts": "export class CartRepository {\n  find(id) { return id; }\n}\n",
}


with description("a building block code declares, which no card holds"):
    with before.all:
        practice = RuleFixture(Ddd, _CART).practice
        node = next(each for each in practice.reading.in_graph.nodes("EntityRoot") if each.name == "Cart")
        self.block = DomainClass.from_graph_node(node, practice)
        self.read = DomainClass("Cart", 1)

    with it("should refuse a description, which no file of it holds"):
        expect(lambda: self.block.span_edited(self.read, "edit_description", {"description": "A shopper's cart."})).to(raise_error(OwnLinesNotWritten))

    with it("should refuse a new member, which the graph reads from its code and cannot read again from a card"):
        expect(lambda: self.block.span_edited(self.read, "new_member", {"declaration": "quantity: int"})).to(raise_error(OwnLinesNotWritten))

    with it("should leave the block it was given as it was"):
        expect((self.read.intent, [each.name for each in self.read.properties])).to(equal(("", [])))
