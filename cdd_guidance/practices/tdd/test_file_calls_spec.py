"""The members each test file's code calls, kept from one read of a graph to the refreshes after it (*TestFileCalls*): a
refresh walks a test file again only when what it calls may have changed, so a class that comes to declare a member
another class declares walks again only the test files that looked that member up on a related class, not every test
file writing its name (card 2f5349326f11)."""

from unittest.mock import patch

from expects import be, contain, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from cdd_guidance.practices.tdd.graph_overlay import TestFileCalls
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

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


# Card 62a0e1cfa506: the first check after a cdd server starts walked the code of every test file again, 1,207 of them
# in this repository and about 15 s, because no saved graph kept what each calls. Clean Engineering's root keeps them
# with the graph, by each test file's text, so a graph opened from its saved file walks only the test files changed since.
with description("the calls of test files kept with the saved graph, taken back by a graph opened from it") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, **_TESTS})
        TestFileCalls().called(self.fixture.practice.reading, _TESTS)
        self.fixture.practice.reading.graph.save_json()
        opened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        opened.reads.open_saved(self.fixture.root)
        reading = opened.practices.named("clean_engineering").reading
        self.walked: list[str] = []
        walk = reading.code_index.file
        self.calls = TestFileCalls()
        with patch.object(reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1]):
            self.called = self.calls.called(reading, {**_TESTS, "tests/shelf_spec.py": _SHELF_SPEC + "    Shelf().count()\n"})

    with it("should not walk again the test file whose text is as it was saved"):
        expect(self.walked).not_to(contain("tests/cart_spec.py"))

    with it("should walk again the test file whose text changed since"):
        expect(self.walked).to(contain("tests/shelf_spec.py"))

    with it("should find what the test file it did not walk calls, among the opened graph's nodes"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Cart", "total")))

    with it("should find what the test file it walked again calls now"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))


# Card 2f5349326f11: the TDD overlay walks test files only on a read that runs the rules, so a refresh that runs none, as a
# restart or a view makes, changed what Clean Engineering declares without the calls of the test files being walked; the
# refresh with the rules after it read the same file as it was, and compared only what that refresh changed.
with description("the calls of test files kept across a refresh with no rules in which a class comes to declare a member, then one with the rules") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, **_TESTS})
        reading = self.fixture.practice.reading
        self.calls = TestFileCalls()
        self.calls.called(reading, _TESTS)
        self.walked = dict(self.calls._calls)
        shelf = self.fixture.root / "shop/shelf.py"
        shelf.write_text(_SHELF_TOTALLED, encoding="utf-8")
        reading.graph.reads.refresh([str(shelf)], apart=False, checks=False)
        reading.graph.refresh([str(shelf)])
        self.called = self.calls.called(reading, _TESTS)

    with it("should walk again the test file that looked the member up on the class and missed"):
        expect(self.calls._calls["tests/shelf_spec.py"]).not_to(be(self.walked["tests/shelf_spec.py"]))

    with it("should find the member the test file calls now"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "total")))
