"""The members each test file's code calls, kept from one read of a graph to the refreshes after it (*TestFileCalls*): a
refresh walks a test file again only when what it calls may have changed, so a class that comes to declare a member
another class declares walks again only the test files that looked that member up on a related class, not every test
file writing its name (card 2f5349326f11)."""

from expects import be, contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from cdd_guidance.practices.tdd.graph_overlay import TestFileCalls

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n"
_SHELF = "class Shelf:\n    def count(self) -> int:\n        return 2\n"
_SHELF_TOTALLED = _SHELF + "\n    def total(self) -> int:\n        return 3\n"
_CART_SPEC = "from shop.cart import Cart\n\n\ndef check():\n    Cart().total()\n"
_SHELF_SPEC = "from shop.shelf import Shelf\n\n\ndef check():\n    Shelf().total()\n"
_TESTS = {"tests/cart_spec.py": _CART_SPEC, "tests/shelf_spec.py": _SHELF_SPEC}


with description("the calls of test files kept across a refresh in which a class comes to declare a member") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, **_TESTS})
        reading = self.fixture.practice.reading
        self.calls = TestFileCalls()
        self.calls.called(reading, _TESTS)
        self.walked = dict(self.calls._calls)
        (self.fixture.root / "shop/shelf.py").write_text(_SHELF_TOTALLED, encoding="utf-8")
        reading.graph.refresh([str(self.fixture.root / "shop/shelf.py")])
        self.called = self.calls.called(reading, _TESTS)

    with it("should keep the calls of the test file that calls the other class's member of that name"):
        expect(self.calls._calls["tests/cart_spec.py"]).to(be(self.walked["tests/cart_spec.py"]))

    with it("should walk again the test file that looked the member up on the class and missed"):
        expect(self.calls._calls["tests/shelf_spec.py"]).not_to(be(self.walked["tests/shelf_spec.py"]))

    with it("should find the member the test file calls now"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "total")))

    with it("should keep the call it made before"):
        expect([(member.get_fact("owner"), member.name) for member in self.called].count(("Cart", "total"))).to(equal(1))
