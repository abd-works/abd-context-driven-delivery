"""A DDD building block's edits refused before any line is written: an edit no file of the block can hold, such as a
description of a block no card holds, or a new member of a block the graph reads from its code."""

from expects import equal, expect, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass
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


# A domain model whose aggregate Ordering holds the value object OrderLine on a card of its own.
_ORDERING = {"shop/.context/domain-model.md": "# Shop\n\n## Sales\n\n### Ordering\n\n#### Order <<Aggregate Root>> <<Entity>>\n\n------\n+ lines: OrderLine\n----\n+ place(): None\n\n#### OrderLine <<Value Object>>\n\n------\n+ title: Title\n+ price: Money\n----\n"}
_ORDER_LINE_CARD = ["#### OrderLine <<Value Object>>", "", "------", "+ title: Title", "+ price: Money", "----", ""]


def _card_edited(block: DomainClass, operation: str, **arguments) -> tuple[list[str], list[str]]:
    """The block's card as the DDD document's adapter renders it, read from its lines, before operation's edit and
    after it."""
    read = block.span_read(_ORDER_LINE_CARD, block._document_adapter().__class__)
    before = block.span_render(read)
    block.span_edited(read, operation, arguments)
    return before, block.span_render(read)


with description("a building block's card rendered again for one edit of its block"):
    with before.all:
        practice = RuleFixture(Ddd, _ORDERING).practice
        node = next(each for each in practice.reading.in_graph.nodes() if each.name == "OrderLine" and each.source is not None)
        self.block = DomainClass.from_graph_node(node, practice)

    with it("should read the card as the block it writes"):
        read = self.block.span_read(_ORDER_LINE_CARD, self.block._document_adapter().__class__)
        expect((read.name, [each.name for each in read.properties])).to(equal(("OrderLine", ["title", "price"])))

    with it("should render the card it read as it was"):
        before, _after = _card_edited(self.block, "set_bases", bases=[])
        expect(before).to(equal(_ORDER_LINE_CARD))

    with context("that renames a member"):
        with it("should write the member's new name on its line"):
            _before, after = _card_edited(self.block, "rename_member", member="ordering/order-line/price", name="cost", named_before={"member": "price"})
            expect(after).to(equal([line.replace("+ price:", "+ cost:") for line in _ORDER_LINE_CARD]))

    with context("that takes a member off"):
        with it("should write the card without the member"):
            _before, after = _card_edited(self.block, "remove_member", member="ordering/order-line/price", named_before={"member": "price"})
            expect(after).to(equal([line for line in _ORDER_LINE_CARD if line != "+ price: Money"]))

    with context("that names a member the card does not write"):
        with it("should refuse it"):
            expect(lambda: _card_edited(self.block, "remove_member", member="ordering/order-line/discount", named_before={"member": "discount"})).to(raise_error(MemberNotOnClass))

    with context("given lines that write no card"):
        with it("should be read as no block"):
            expect(self.block.span_read(["## Catalog | custom", "", "A book has one price."], self.block._document_adapter().__class__)).to(equal(None))
