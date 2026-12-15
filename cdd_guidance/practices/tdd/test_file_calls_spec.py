"""The members each test file's code calls, kept from one read of a graph to the refreshes after it (*TestFileCalls*): a
refresh walks a test file again only when what it calls may have changed, so a class that comes to declare a member
another class declares walks again only the test files that looked that member up on a related class, not every test
file writing its name (card 2f5349326f11)."""

from unittest.mock import patch

from expects import be, contain, equal, expect
from mamba import before, context, description, it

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


# Cards 602dc28cef6c and 8171655e763e: a graph read by names holds the code of the files opened since, 18 classes of
# this repository's, yet the first refresh with the rules walked the code of every one of its 1,207 test files, 16 s of
# a 22 s after-edit check and 10 s of a story map's drawing. A test file whose words name nothing the graph holds of
# the code reaches none of it, so it is walked only once something it names is read.
_TOOL_SPEC = "from kit.tool import Tool\n\n\ndef check():\n    Tool().use()\n"
_TOOL = "class Tool:\n    def use(self) -> int:\n        return 4\n"

with description("the calls of test files, in a graph that holds only some of the code") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "tests/cart_spec.py": _CART_SPEC, "tests/tool_spec.py": _TOOL_SPEC})
        self.reading = self.fixture.practice.reading
        self.tests = {"tests/cart_spec.py": _CART_SPEC, "tests/tool_spec.py": _TOOL_SPEC}
        self.calls = TestFileCalls()
        self.walked: list[str] = []
        walk = self.reading.code_index.file
        self.walking = patch.object(self.reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1])
        with self.walking:
            self.calls.called(self.reading, self.tests)

    with it("should walk the test file that names a class the graph holds"):
        expect(self.walked).to(contain("tests/cart_spec.py"))

    with it("should not walk the test file that names nothing the graph holds"):
        expect(self.walked).not_to(contain("tests/tool_spec.py"))

    with context("that then reads the code the other test file names"):
        with before.all:
            (self.fixture.root / "kit").mkdir()
            (self.fixture.root / "kit/tool.py").write_text(_TOOL, encoding="utf-8")
            self.reading.graph.refresh([str(self.fixture.root / "kit/tool.py")])
            self.walked.clear()
            walk = self.reading.code_index.file
            with patch.object(self.reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1]):
                self.called = self.calls.called(self.reading, self.tests)

        with it("should walk the test file that names it"):
            expect(self.walked).to(contain("tests/tool_spec.py"))

        with it("should find the member that test file calls"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Tool", "use")))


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


# Card 6d6f0b9bd93e: a refresh reads every node of a changed file again, each a new node of the identity it replaces, so a
# test file that called any member of it counted that member as gone and was walked again: a check of graph.py after a
# change elsewhere in it walked every test file calling a Graph member, 8 to 21 s against its 5 s limit.
_CART_WITH_COUNT = _CART + "\n    def count(self) -> int:\n        return 1\n"
_CART_COUNT_CHANGED = _CART + "\n    def count(self) -> int:\n        return len(str(2))\n"
_CART_TOTAL_CHANGED = "class Cart:\n    def total(self) -> int:\n        return len(str(3))\n\n    def count(self) -> int:\n        return len(str(2))\n"

with description("the calls of test files kept across a refresh that reads again the file of a member they call") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART_WITH_COUNT, "tests/cart_spec.py": _CART_SPEC})
        self.reading = self.fixture.practice.reading
        self.tests = {"tests/cart_spec.py": _CART_SPEC}
        self.calls = TestFileCalls()
        self.calls.called(self.reading, self.tests)
        self.walked: list[str] = []

    def refreshed_with(self, text: str) -> list:
        cart = self.fixture.root / "shop/cart.py"
        cart.write_text(text, encoding="utf-8")
        self.reading.graph.refresh([str(cart)])
        self.walked.clear()
        walk = self.reading.code_index.file
        with patch.object(self.reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1]):
            return self.calls.called(self.reading, self.tests)

    with context("whose change leaves the member the test file calls as it was"):
        with before.all:
            self.called = self.refreshed_with(_CART_COUNT_CHANGED)

        with it("should not walk the test file again"):
            expect(self.walked).not_to(contain("tests/cart_spec.py"))

        with it("should find the member it calls among the nodes read again"):
            total = next(member for member in self.called if member.name == "total")
            expect(self.reading.in_graph.node(total.node_id)).to(be(total))

    with context("whose change rewrites the body of the member the test file calls"):
        with before.all:
            self.called = self.refreshed_with(_CART_TOTAL_CHANGED)

        with it("should not walk the test file again, since a body changes none of what the file calls"):
            expect(self.walked).not_to(contain("tests/cart_spec.py"))

        with it("should find the member it calls among the nodes read again"):
            total = next(member for member in self.called if member.name == "total")
            expect(self.reading.in_graph.node(total.node_id)).to(be(total))

    with context("whose change removes the member the test file calls"):
        with before.all:
            self.called = self.refreshed_with("class Cart:\n    def count(self) -> int:\n        return 1\n")

        with it("should walk the test file again"):
            expect(self.walked).to(contain("tests/cart_spec.py"))

        with it("should call no member of that name now"):
            expect([member.name for member in self.called]).not_to(contain("total"))
