"""What the tests reach in the code under test, kept through a refresh of one file (*CodeUnderTest*): a
refresh that changed nothing it reads, such as a comment added to the file, keeps on each node read again whether a
test reaches it, as a fresh read finds it, without working it out again over every operation of the repository; one
that changed what a test reaches works it out again (card 2f5349326f11)."""

from expects import equal, expect
from mamba import _it, before, context, description, it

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
    """A shop read whole, the cart's unless another is given, then refreshed after each file of written is written as its
    text, the refresh naming those files unless refreshed names others: how many times the code under test was worked
    out over the refresh, and whether a test reaches each operation, beside what a fresh read of the shop as it is now
    finds."""

    def __init__(self, written: dict[str, str], shop: dict[str, str] = _SHOP, refreshed: tuple[str, ...] | None = None, opened_again: bool = False) -> None:
        fixture = RuleFixture(CleanEngineering, shop, beside=(Bdd,))
        graph = fixture.practice.reading.graph
        if opened_again:
            # As a restarted cdd server opens the graph its last run saved, having worked out nothing yet.
            graph = reopened_from_save(fixture.root)
        for file, text in written.items():
            (fixture.root / file).write_text(text, encoding="utf-8")
        worked_out: list[int] = []
        record = graph_overlay.CodeUnderTest.record
        graph_overlay.CodeUnderTest.record = lambda under_test: (worked_out.append(1), record(under_test))[1]
        try:
            graph.refresh([str(fixture.root / named) for named in (refreshed if refreshed is not None else tuple(written))])
        finally:
            graph_overlay.CodeUnderTest.record = record
        self.worked_out = len(worked_out)
        self.reached = _reached(graph.practices.named("clean_engineering").reading)
        self.fresh = _reached(RuleFixture(CleanEngineering, {**shop, **written}, beside=(Bdd,)).practice.reading)
        self.fixture = fixture


def _reached(reading) -> list[tuple[str, object]]:
    return sorted((node.name, node.get_fact("reached_by_a_test")) for node in reading.in_graph.nodes("Operation"))


with description("what the tests reach in the code under test, through a refresh of one file") as self:
    # Card 2f5349326f11: a story map described by hand, a document Clean Engineering holds and reads no code from, worked
    # out again what every test reaches over every operation of this repository, 2 s of the edit.
    with context("that changes only a document beside the code"):
        with before.all:
            self.refreshed = _Refreshed({"docs/notes.md": _NOTES + "\nIt counts them too.\n"})

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

        with context("first after the graph is opened from its saved file"):
            with before.all:
                self.refreshed = _Refreshed({"docs/notes.md": _NOTES + "\nIt counts them too.\n"}, opened_again=True)

            with it("should not work out again what the tests reach"):
                expect(self.refreshed.worked_out).to(equal(0))

            with it("should hold whether a test reaches each operation as a fresh read does"):
                expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that adds a comment above its class, moving its lines"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": "# the shop's cart\n" + _CART})

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    # Card 3f1a7a65122c: a step reworded in a scenarios file reads its story tests again with it, unchanged, and what
    # every test reaches was worked out again, 1 s of a validate of this repository.
    with context("that adds a comment above its class, beside its spec and a scenarios file read again unchanged"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": "# the shop's cart\n" + _CART}, refreshed=("shop/cart.py", "shop/cart_spec.py", "docs/cart_story.test.md"))

        with it("should not work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(0))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that makes an operation a test reaches call another"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": _CART.replace("return 1", "return self.count()")})

        with it("should work out again what the tests reach"):
            expect(self.refreshed.worked_out).to(equal(1))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that empties the body of an operation"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": _CART.replace("return 2", "...")})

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


# Card 5e9b8174d969: a test file's walk leaves out the functions Clean Engineering holds of it, so each shape of test code
# is reached either through that function's own links or through the walk of the code around it.
_SHAPES_CART = (
    "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def count(self) -> int:\n        return 2\n\n"
    "    def size(self) -> int:\n        return 3\n\n    def first(self) -> int:\n        return 4\n\n    def last(self) -> int:\n        return 5\n"
)
_SHAPES_TEST = (
    "from mamba import description, it\nfrom shop.cart import Cart\n\n\ndef counted(value):\n    return lambda function: function\n\n\n"
    "def test_nested():\n    def inner():\n        Cart().total()\n    inner()\n\n\n"
    "@counted(Cart().count())\ndef test_decorated():\n    pass\n\n\n"
    "class TestCart:\n    def test_size(self):\n        Cart().size()\n\n\n"
    "with description('a cart'):\n    with it('should give its first'):\n        first = lambda: Cart().first()\n        first()\n"
)

with description("what each shape of test code in a test file reaches in the code under test") as self:
    with before.all:
        reading = RuleFixture(CleanEngineering, {"shop/cart.py": _SHAPES_CART, "shop/cart_test.py": _SHAPES_TEST}, beside=(Bdd,)).practice.reading
        self.reached = dict(_reached(reading))

    with it("should hold the operation a function nested in a test function calls as reached by a test"):
        expect(self.reached["total"]).to(equal(True))

    with it("should hold the operation a test function's decorator line calls as reached by a test"):
        expect(self.reached["count"]).to(equal(True))

    with it("should hold the operation a test class's method calls as reached by a test"):
        expect(self.reached["size"]).to(equal(True))

    with it("should hold the operation a lambda in a spec block calls as reached by a test"):
        expect(self.reached["first"]).to(equal(True))

    with it("should hold the operation no test code calls as reached by none"):
        expect(self.reached["last"]).to(equal(False))


# Card 5e9b8174d969: the refreshes test_file_calls_spec walks with calls written outside any function, here with the calls
# inside test functions, which the code under test follows through each function's own links.
_TEST_SHOP = {"shop/cart.py": _CART, "shop/cart_test.py": _CART_TEST}
_COUNTED = "from shop.cart import Cart\n\n\nCart().total()\n\ndef test_count():\n    Cart().count()\n"
_BASKET = "class Basket:\n    def first(self) -> int:\n        return 1\n"
_CRATE = "class Crate:\n    def first(self) -> int:\n        return 2\n"
_STORE_BASKET = "from shop.basket import Basket\n\n\nclass Store:\n    def items(self) -> Basket:\n        return Basket()\n"
_STORE_CRATE = "from shop.crate import Crate\n\n\nclass Store:\n    def items(self) -> Crate:\n        return Crate()\n"
_STORE_TEST = "from shop.store import Store\n\n\ndef test_first():\n    Store().items().first()\n"
_SHELF = "class Shelf:\n    def count(self) -> int:\n        return 2\n"
_SHELF_TEST = "from shop.shelf import Shelf\n\n\ndef test_total():\n    Shelf().total()\n"

with description("what test functions reach in the code under test, through a refresh") as self:
    with context("that edits a test function to call another member"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart_test.py": _CART_TEST.replace("count", "total")}, shop=_TEST_SHOP)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that renames a member and the test function that calls it"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": _CART.replace("count", "tally"), "shop/cart_test.py": _CART_TEST.replace("count", "tally")}, shop=_TEST_SHOP)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("of other code, after a test file changed that the graph has not read again"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart_test.py": _COUNTED, "shop/cart.py": "# the shop's cart\n" + _CART}, shop=_TEST_SHOP, refreshed=("shop/cart.py",))

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("in which a class comes to declare a member a test function looked up on it"):
        with before.all:
            shop = {"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "shop/cart_test.py": _CART_TEST, "tests/shelf_spec.py": _SHELF_TEST}
            self.refreshed = _Refreshed({"shop/shelf.py": _SHELF + "\n    def total(self) -> int:\n        return 3\n"}, shop=shop)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that rewrites the body of a member a test function calls"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": _CART.replace("return 2", "return len(str(2))")}, shop=_TEST_SHOP)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that removes the member a test function calls"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": "class Cart:\n    def total(self) -> int:\n        return 1\n"}, shop=_TEST_SHOP)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    with context("that makes the member a test function calls call another"):
        with before.all:
            self.refreshed = _Refreshed({"shop/cart.py": _CART.replace("return 2", "return self.total()")}, shop=_TEST_SHOP)

        with it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))

    # Clean Engineering keeps the call a chained call made before the member before it changed its return type, in a
    # test function as in production code, so a fresh read reaches Crate.first and the refresh Basket.first: reported to
    # the lead as Clean Engineering's relinking (relinked_files.py), whose card makes this example run.
    with context("that changes the return type of a member under a test function's chained call"):
        with before.all:
            shop = {"shop/basket.py": _BASKET, "shop/crate.py": _CRATE, "shop/store.py": _STORE_BASKET, "tests/store_spec.py": _STORE_TEST}
            self.refreshed = _Refreshed({"shop/store.py": _STORE_CRATE}, shop=shop)

        with _it("should hold whether a test reaches each operation as a fresh read does"):
            expect(self.refreshed.reached).to(equal(self.refreshed.fresh))
