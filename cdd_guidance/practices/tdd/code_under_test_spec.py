"""What the tests reach in the code under test, kept through a refresh of one production file (*CodeUnderTest*): a
refresh that changed nothing it reads, such as a comment added to the file, keeps on each node read again whether a
test reaches it, as a fresh read finds it, without working it out again over every operation of the repository; one
that changed what a test reaches works it out again (card 2f5349326f11)."""

from expects import equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices and TDD with the practice catalogue
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.tdd import graph_overlay
from harness.graph.rule_fixture import RuleFixture

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def count(self) -> int:\n        return 2\n"
_CART_SPEC = "from mamba import description, it\nfrom shop.cart import Cart\n\nwith description('a cart'):\n    with it('should total'):\n        Cart().total()\n"
_SHOP = {"shop/cart.py": _CART, "shop/cart_spec.py": _CART_SPEC}


class _Refreshed:
    """The shop read whole, then refreshed after the cart is written as cart: how many times the code under test was
    worked out over the refresh, and whether a test reaches each operation, beside what a fresh read of the shop as it
    is now finds."""

    def __init__(self, cart: str) -> None:
        fixture = RuleFixture(CleanEngineering, _SHOP, beside=(Bdd,))
        reading = fixture.practice.reading
        (fixture.root / "shop/cart.py").write_text(cart, encoding="utf-8")
        worked_out: list[int] = []
        record = graph_overlay.CodeUnderTest.record
        graph_overlay.CodeUnderTest.record = lambda under_test: (worked_out.append(1), record(under_test))[1]
        try:
            reading.graph.refresh([str(fixture.root / "shop/cart.py")])
        finally:
            graph_overlay.CodeUnderTest.record = record
        self.worked_out = len(worked_out)
        self.reached = _reached(fixture)
        self.fresh = _reached(RuleFixture(CleanEngineering, {**_SHOP, "shop/cart.py": cart}, beside=(Bdd,)))
        self.fixture = fixture


def _reached(fixture: RuleFixture) -> list[tuple[str, object]]:
    return sorted((node.name, node.get_fact("reached_by_a_test")) for node in fixture.practice.reading.in_graph.nodes("Operation"))


with description("what the tests reach in the code under test, through a refresh of one production file") as self:
    with context("that adds a comment above its class, moving its lines"):
        with before.all:
            self.refreshed = _Refreshed("# the shop's cart\n" + _CART)

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that makes an operation a test reaches call another"):
        with before.all:
            self.refreshed = _Refreshed(_CART.replace("return 1", "return self.count()"))

        with it("should work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(1))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that empties the body of an operation"):
        with before.all:
            self.refreshed = _Refreshed(_CART.replace("return 2", "..."))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))
