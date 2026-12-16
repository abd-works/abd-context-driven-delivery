"""What the tests reach in the code under test, kept through a refresh of one file (*CodeUnderTest*): a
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
from harness.graph.spec_support import reopened_from_save

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def count(self) -> int:\n        return 2\n"
_CART_SPEC = "from mamba import description, it\nfrom shop.cart import Cart\n\nwith description('a cart'):\n    with it('should total'):\n        Cart().total()\n"
_NOTES = "# Notes\n\nThe [cart](../shop/cart.py) totals what is in it.\n"
_SHOP = {"shop/cart.py": _CART, "shop/cart_spec.py": _CART_SPEC, "docs/notes.md": _NOTES, "docs/cart_story.test.md": "# Cart\n"}


class _Refreshed:
    """The shop read whole, then refreshed after its file is written as text, the cart unless another is named: how many
    times the code under test was worked out over the refresh, and whether a test reaches each operation, beside what a
    fresh read of the shop as it is now finds."""

    def __init__(self, text: str, file: str = "shop/cart.py", opened_again: bool = False, beside: tuple[str, ...] = ()) -> None:
        fixture = RuleFixture(CleanEngineering, _SHOP, beside=(Bdd,))
        graph = fixture.practice.reading.graph
        if opened_again:
            # As a restarted cdd server opens the graph its last run saved, having worked out nothing yet.
            graph = reopened_from_save(fixture.root)
        (fixture.root / file).write_text(text, encoding="utf-8")
        worked_out: list[int] = []
        record = graph_overlay.CodeUnderTest.record
        graph_overlay.CodeUnderTest.record = lambda under_test: (worked_out.append(1), record(under_test))[1]
        try:
            graph.refresh([str(fixture.root / named) for named in (file, *beside)])
        finally:
            graph_overlay.CodeUnderTest.record = record
        self.worked_out = len(worked_out)
        self.reached = _reached(graph.practices.named("clean_engineering").reading)
        self.fresh = _reached(RuleFixture(CleanEngineering, {**_SHOP, file: text}, beside=(Bdd,)).practice.reading)
        self.fixture = fixture


def _reached(reading) -> list[tuple[str, object]]:
    return sorted((node.name, node.get_fact("reached_by_a_test")) for node in reading.in_graph.nodes("Operation"))


with description("what the tests reach in the code under test, through a refresh of one file") as self:
    # Card 2f5349326f11: a story map described by hand, a document Clean Engineering holds and reads no code from, worked
    # out again what every test reaches over every operation of this repository, 2 s of the edit.
    with context("that changes only a document beside the code"):
        with before.all:
            self.refreshed = _Refreshed(_NOTES + "\nIt counts them too.\n", file="docs/notes.md")

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

        with context("first after the graph is opened from its saved file"):
            with before.all:
                self.refreshed = _Refreshed(_NOTES + "\nIt counts them too.\n", file="docs/notes.md", opened_again=True)

            with it("should not work out again what the tests reach"):
                expect(self.refreshed.worked_out).to(equal(0))

            with it("should hold whether a test reaches each operation as a fresh read does"):
                expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that adds a comment above its class, moving its lines"):
        with before.all:
            self.refreshed = _Refreshed("# the shop's cart\n" + _CART)

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    # Card 3f1a7a65122c: a step reworded in a scenarios file reads its story tests again with it, unchanged, and what
    # every test reaches was worked out again, 1 s of a validate of this repository.
    with context("that adds a comment above its class, beside its spec and a scenarios file read again unchanged"):
        with before.all:
            self.refreshed = _Refreshed("# the shop's cart\n" + _CART, beside=("shop/cart_spec.py", "docs/cart_story.test.md"))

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


# Card ff16edb05e9a: a test file's walk reads only its code outside its own functions, which Clean Engineering's read
# walked already, so what a test function calls is reached through its own links.
_CART_TEST = "from shop.cart import Cart\n\n\ndef test_count():\n    Cart().count()\n"

with description("what a test file's own test functions reach in the code under test") as self:
    with before.all:
        reading = RuleFixture(CleanEngineering, {"shop/cart.py": _CART, "shop/cart_test.py": _CART_TEST}, beside=(Bdd,)).practice.reading
        self.reached = dict(_reached(reading))

    with it("should hold the operation a test function calls as reached by a test"):
        expect(self.reached["count"]).to(equal(True))

    with it("should hold the operation no test calls as reached by none"):
        expect(self.reached["total"]).to(equal(False))
