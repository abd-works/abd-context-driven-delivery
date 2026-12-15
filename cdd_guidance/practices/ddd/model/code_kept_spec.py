"""What an edit of a domain block must leave of a code file: one its language reads, with every word a person wrote but
those the edit takes out (cards 73f62b9364a9 and 593fe059c14b)."""

from expects import be_none, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model import event_in_code
from cdd_guidance.practices.ddd.model.code_kept import CodeKept, CodeNotKept
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, BOTH_FILES, ORDER_PY, DomainOnGraph

_PY, _TS = "ordering/order/order.py", "ordering/order/order.ts"
_PLACED = """@domain_event
class OrderPlaced:
    # the order
    orderId: OrderId
    total: Money  # in euros

    def is_big(self, at: Date) -> bool:
        return self.total > 1
"""
_CHECKOUT = """export class Checkout {
  checkOut({ price, at }: Sale, @valid() order: Order): void {
    ring(price, at);
  }
}
"""


def _refusal(file: str, before: str, after: str, *taken: str) -> str | None:
    """Why the edit of file from before to after, which takes out taken, is refused; none when it is not."""
    try:
        CodeKept(file, before.splitlines(True)).check(after.splitlines(True), taken)
    except CodeNotKept as refused:
        return str(refused)
    return None


with description("a code file an edit of a domain block writes") as self:
    with context("that its language read before"):
        with it("should not be left with a bracket open, in either language"):
            refused = [_refusal(_PY, _PLACED, _PLACED.replace("at: Date)", "at: Date")), _refusal(_TS, _CHECKOUT, _CHECKOUT.replace("price, at);", "price, at;"))]
            expect([f"it would leave {file} so that its language cannot read it" in said for file, said in zip((_PY, _TS), refused)]).to(equal([True, True]))

        with it("should not be left with one parameter twice"):
            expect(_refusal(_PY, _PLACED, _PLACED.replace("at: Date)", "at: Date, at: Date)"))).to(contain("duplicate argument 'at'"))

        with it("should not count a bracket a string or a comment writes"):
            expect(_refusal(_TS, _CHECKOUT, _CHECKOUT.replace("ring(price, at);", "ring(price, at); // :)\n    say('(');"))).to(be_none)

    with context("that its language could not read before"):
        with it("should be written all the same, since the edit broke nothing"):
            expect(_refusal(_PY, f"{_PLACED}\nif (\n", f"{_PLACED}\nif (\n\nx: int\n")).to(be_none)

    with context("with one thing taken out"):
        with it("should lose the line that declares it, with the comments on it and over it"):
            kept = [_refusal(_PY, _PLACED, _PLACED.replace(f"{line}\n", ""), name, kind) for line, name, kind in (("    # the order\n    orderId: OrderId", "orderId", "OrderId"), ("    total: Money  # in euros", "total", "Money"))]
            expect(kept).to(equal([None, None]))

        with it("should lose a parameter with the mark it wears"):
            expect(_refusal(_TS, _CHECKOUT, _CHECKOUT.replace(", @valid() order: Order", ""), "order", "Order")).to(be_none)

        with it("should not lose what stands beside it, each word of it named"):
            refused = [_refusal(_TS, _CHECKOUT, _CHECKOUT.replace("{ price, at }: Sale, @valid() order: Order", ""), "order", "Order"), _refusal(_PY, _PLACED, _PLACED.partition("\n    def")[0] + "\n", "total", "Money")]
            expect([said.partition(" out of ")[0] for said in refused]).to(equal(["this edit is refused: it would take `price`, `at`, `Sale`", "this edit is refused: it would take `is_big`, `at`, `Date`, `bool`, `1`"]))

    with context("whose edit would take out a method a person wrote"):
        with before.all:
            placed = ORDER_PY + '\n\n@domain_event\nclass OrderPlaced:\n    """Module: Ordering | custom · Order"""\n\n    orderId: OrderId\n\n    def is_late(self) -> bool:\n        return False\n'
            self.shop = DomainOnGraph(code=placed, basket_code=BASKET_PY, formats=BOTH_FILES)
            self.before = self.shop.texts()
            carrying = event_in_code.PayloadFields.carrying
            # An edit that loses the method, as no edit does today.
            event_in_code.PayloadFields.carrying = lambda fields, card: carrying(fields, card)[:-3]
            try:
                self.shop.edited("ordering/order/order-placed", "set_payload", ["orderId: OrderId", "total: Title"])
            except CodeNotKept as refused:
                self.refused = str(refused)
            finally:
                event_in_code.PayloadFields.carrying = carrying

        with it("should be left as it was, the domain model with it, the refusal naming what would be gone"):
            expect((self.refused.partition(", which")[0], self.shop.texts() == self.before, self.shop.held == self.shop.read_afresh)).to(equal(("this edit is refused: it would take `is_late`, `bool`, `False` out of ordering/order/order.py", True, True)))
