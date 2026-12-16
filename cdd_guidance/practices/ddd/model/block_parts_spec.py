"""What a block's card says of its members, edited by DDD's node tools in the domain model: the rules a member keeps, the
classes the block depends on, and the concepts its members serve. Each edit writes its own lines, every other line as a
person wrote it, and leaves the graph as a read of the document gives it."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DomainOnGraph

_ORDER = "ordering/order/order"
_PLACE = "+ place(): OrderPlaced\n\t-> Basket.empty()\n\t// told once to the customer\n"
_CANCEL = "+ cancel(): void\n\t-> Payment.refund()\n\t// never once it is sent\n"
_PLACED = "----\n+ place(): OrderPlaced\n"
# The bookshop whose root writes its rules below its calls, as the domain models of real projects do.
_SHOP = BOOKSHOP.replace(_PLACED, f"----\n{_PLACE}{_CANCEL}", 1)


class _Edited:
    """The document after each of edits, made in turn on the root of the bookshop, with what the graph then holds."""

    def __init__(self, *edits: tuple) -> None:
        self.shop = DomainOnGraph(text=_SHOP)
        self.texts = []
        for edit in edits:
            self.shop.edited(_ORDER, *edit)
            self.texts.append(self.shop.text)


with description("what a block's card says of its members") as self:
    with context("with a rule given to an operation, worded anew and taken off"):
        with before.all:
            place = f"{_ORDER}/place"
            self.edited = _Edited(("new_invariant", place, "paid first"), ("edit_invariant", place, "paid first", "paid in full"), ("remove_invariant", place, "paid in full"))

        with after.all:
            self.edited.shop.removed()

        with it("should write the rule below the rules the operation has, then as it is worded, then no more"):
            expect(self.edited.texts).to(equal([_SHOP.replace(_PLACE, f"{_PLACE}\t// paid first\n"), _SHOP.replace(_PLACE, f"{_PLACE}\t// paid in full\n"), _SHOP]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

    with context("with a rule given to a property"):
        with before.all:
            self.edited = _Edited(("new_invariant", f"{_ORDER}/payment", "asked for once"))

        with after.all:
            self.edited.shop.removed()

        with it("should write it under the property"):
            expect(self.edited.shop.text).to(contain("+ << association >> payment: Payment\n\t// asked for once\n----\n"))

    with context("with a class it depends on linked, said otherwise and taken off"):
        with before.all:
            line = "ordering/order/order-line"
            self.edited = _Edited(("link", "dependsOn", line), ("relink", "dependsOn", line, f"[counts](#{line})"), ("unlink", "dependsOn", line))

        with after.all:
            self.edited.shop.removed()

        with it("should write the arrow below its members, then as it says, then no more"):
            expect(self.edited.texts).to(equal([_SHOP.replace(_CANCEL, f"{_CANCEL}---<<{says}>>--> OrderLine\n") for says in ("uses", "counts")] + [_SHOP]))

    with context("with an operation whose rule stands below its calls put under a concept"):
        with before.all:
            self.edited = _Edited(("new_concept", "Placing", [f"{_ORDER}/payment", f"{_ORDER}/place"], "Keeping"))

        with after.all:
            self.edited.shop.removed()

        with it("should move the operation with its calls and its rule as they are written"):
            expect(self.edited.shop.text).to(contain(f"// Placing\n+ << association >> payment: Payment\n{_PLACE}"))

        with it("should leave the rule under no other member"):
            expect(self.edited.shop.text.count("// told once to the customer")).to(equal(1))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))
