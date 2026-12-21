"""The members each test file's code calls, kept from one read of a graph to the refreshes after it (*TestFileCalls*): a
refresh walks a test file again only when what it calls may have changed, so a class that comes to declare a member
another class declares walks again only the test files that looked that member up on a related class, not every test
file writing its name (card 2f5349326f11)."""

from unittest.mock import patch

from expects import be, contain, equal, expect, have_len
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from cdd_guidance.practices.tdd.graph_overlay import TestFileCalls
from harness.graph.file_lines import text_at
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n"
_SHELF = "class Shelf:\n    def count(self) -> int:\n        return 2\n"
_SHELF_TOTALLED = _SHELF + "\n    def total(self) -> int:\n        return 3\n"
_CART_SPEC = "from shop.cart import Cart\n\nCart().total()\n"
_SHELF_SPEC = "from shop.shelf import Shelf\n\nShelf().total()\n"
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


# Card ff16edb05e9a: reading harness/graph by Clean Engineering walked the whole text of each of its 177 test files, 2.3 s
# of the TDD overlay's 3.0 s, though Clean Engineering's read had walked each function those files declare already, and
# the code under test follows each one's calls from its node (``CodeUnderTest._reached``). A test file's walk reads only
# the code outside the functions the graph holds of it, such as a spec's blocks.
_MIXED_SPEC = "from shop.cart import Cart\nfrom shop.shelf import Shelf\n\nShelf().count()\n\n\ndef check():\n    Cart().total()\n"

with description("the calls of a test file that declares functions of its own") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/mixed_spec.py": _MIXED_SPEC})
        reading = self.fixture.practice.reading
        self.spans: list[str] = []
        reach_of = type(reading.code_index.file("tests/mixed_spec.py")).reach_of
        with patch.object(type(reading.code_index.file("tests/mixed_spec.py")), "reach_of", lambda file, span: (self.spans.append(span.text), reach_of(file, span))[1]):
            self.called = TestFileCalls().called(reading, {"tests/mixed_spec.py": _MIXED_SPEC})

    with it("should walk the code outside its functions"):
        expect([span for span in self.spans if "Shelf().count()" in span]).to(have_len(1))

    with it("should not walk the code of its functions again"):
        expect([span for span in self.spans if "total" in span]).to(equal([]))

    with it("should find what the code outside its functions calls"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))


# Card 5e9b8174d969: the code under test follows the functions of test code alone through their own links, so a file a
# test reads that is not test code, such as a helper a story test names, keeps its functions in its walk, and so does a
# test file whose text is no longer the one Clean Engineering read, whose functions may stand on other lines now.
_HELPER = "from shop.cart import Cart\n\n\ndef make():\n    return Cart().total()\n"
_CHECK_SPEC = "from shop.cart import Cart\nfrom shop.shelf import Shelf\n\n\ndef check():\n    Cart().total()\n"
_CHECK_SPEC_CHANGED = "from shop.cart import Cart\nfrom shop.shelf import Shelf\n\n\nShelf().count()\n\n\ndef check():\n    Cart().total()\n"

with description("the calls of a file walked for a test that is not test code") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/helpers.py": _HELPER})
        self.called = TestFileCalls().called(self.fixture.practice.reading, {"shop/helpers.py": _HELPER})

    with it("should find what its functions call"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Cart", "total")))

# Card 7d99c1565902: whether a test file is the text Clean Engineering read is told by the text, not by where its
# functions' names stand, so a body edited in place, or a line added above a function whose short name the line writes,
# is walked whole until Clean Engineering reads the file again.
_T_SPEC = "from shop.cart import Cart\nfrom shop.shelf import Shelf\n\n\ndef t():\n    Cart().total()\n"
_CHECK_EDITED = _CHECK_SPEC.replace("Cart().total()", "Shelf().count()")
_CART_TS = "export class Cart {\n  total(): number {\n    return 1;\n  }\n}\n"
_SHELF_TS = "export class Shelf {\n  count(): number {\n    return 2;\n  }\n}\n"
_CHECK_TS = "import { Cart } from '../shop/cart';\nimport { Shelf } from '../shop/shelf';\n\nfunction check() {\n  new Cart().total();\n}\n"
# The function's closing bracket taken out, and a call written after it.
_CHECK_TS_UNCLOSED = _CHECK_TS.removesuffix("}\n") + "\nnew Shelf().count();\n"


def _called_after_edit(read: str, edited: str) -> list:
    """What a test file's code calls once edited on disk to edited, after the graph read it as read and the overlay
    walked it so, as the overlay walks every read with the rules."""
    fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/check_spec.py": read})
    calls = TestFileCalls()
    calls.called(fixture.practice.reading, {"tests/check_spec.py": read})
    return calls.called(fixture.practice.reading, {"tests/check_spec.py": edited})


with description("the calls of a test file changed since the graph read it") as self:
    with context("with a line added where a function stood"):
        with before.all:
            self.called = _called_after_edit(_CHECK_SPEC, _CHECK_SPEC_CHANGED)

        with it("should find what the code now written there calls"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with context("with a function's body edited in place, every function on its line"):
        with before.all:
            self.called = _called_after_edit(_CHECK_SPEC, _CHECK_SPEC.replace("Cart().total()", "Shelf().count()"))

        with it("should find what the body calls now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with context("with a line added above a function of a short name the line writes"):
        with before.all:
            self.called = _called_after_edit(_T_SPEC, _T_SPEC.replace("\n\n\ndef t", "\n\n\nShelf().count()\n\n\ndef t"))

        with it("should find what the line added calls"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with context("with nothing changed"):
        with before.all:
            self.called = _called_after_edit(_CHECK_SPEC, _CHECK_SPEC)

        with it("should not walk the code of its functions again"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).not_to(contain(("Cart", "total")))

    # Card ffdd3688b48f: the text a test file's functions were read from is the one Clean Engineering parsed, which the
    # first walk after it need not see: the file may be edited between them, on a graph read whole, one refreshed with no
    # rules, or one opened from its save.
    with context("edited in place after the read, before the first walk"):
        with before.all:
            fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/check_spec.py": _CHECK_SPEC})
            self.called = TestFileCalls().called(fixture.practice.reading, {"tests/check_spec.py": _CHECK_EDITED})

        with it("should find what the body calls now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with context("read again by a refresh with no rules, then edited in place before a refresh with them"):
        with before.all:
            fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/check_spec.py": _CHECK_SPEC})
            reading = fixture.practice.reading
            calls = TestFileCalls()
            calls.called(reading, {"tests/check_spec.py": _CHECK_SPEC})
            spec = fixture.root / "tests/check_spec.py"
            reading.graph.reads.refresh([str(spec)], checks=False)
            spec.write_text(_CHECK_EDITED, encoding="utf-8")
            self.called = calls.called(reading, {"tests/check_spec.py": _CHECK_EDITED})

        with it("should find what the body calls now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with context("in a graph opened from its save, edited in place since"):
        with before.all:
            fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/check_spec.py": _CHECK_SPEC})
            files = [fixture.root / path for path in ("shop/cart.py", "shop/shelf.py", "tests/check_spec.py")]
            named = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            named.load_json(fixture.root)
            named.reads.open_files(files)
            TestFileCalls().called(named.practices.named("clean_engineering").reading, {"tests/check_spec.py": _CHECK_SPEC})
            named.save_json()
            opened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            opened.load_json(fixture.root)
            opened.reads.open_files(files)
            (fixture.root / "tests/check_spec.py").write_text(_CHECK_EDITED, encoding="utf-8")
            self.called = TestFileCalls().called(opened.practices.named("clean_engineering").reading, {"tests/check_spec.py": _CHECK_EDITED})

        with it("should find what the body calls now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    # Card aa3627b6db2e: a refresh of a file that no longer parses reads none of its functions, so the walk reads it whole.
    with context("edited in place into a syntax error, then refreshed"):
        with before.all:
            fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, "tests/check_spec.py": _CHECK_SPEC})
            reading = fixture.practice.reading
            calls = TestFileCalls()
            calls.called(reading, {"tests/check_spec.py": _CHECK_SPEC})
            broken = _CHECK_EDITED + "\n\ndef broken(:\n    pass\n"
            spec = fixture.root / "tests/check_spec.py"
            spec.write_text(broken, encoding="utf-8")
            reading.graph.refresh([str(spec)])
            self.called = calls.called(reading, {"tests/check_spec.py": broken})

        with it("should find what the body calls now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    # A script with a bracket that has no other is read for what its declarations give, so its functions keep nodes
    # whose lines may run over code outside them now.
    with context("a script edited so a function's bracket has no other, then refreshed"):
        with before.all:
            fixture = practice_from_files({"shop/cart.ts": _CART_TS, "shop/shelf.ts": _SHELF_TS, "tests/check.spec.ts": _CHECK_TS})
            reading = fixture.practice.reading
            calls = TestFileCalls()
            calls.called(reading, {"tests/check.spec.ts": _CHECK_TS})
            spec = fixture.root / "tests/check.spec.ts"
            spec.write_text(_CHECK_TS_UNCLOSED, encoding="utf-8")
            reading.graph.refresh([str(spec)])
            self.called = calls.called(reading, {"tests/check.spec.ts": _CHECK_TS_UNCLOSED})

        with it("should find what the code after the function calls"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))


# Card aa3627b6db2e: an editor on Windows saves a test file with its lines ended by a carriage return and a new line, and
# may put a byte-order mark first; the walk reads the file as the parse did, so its functions are not walked again.
with description("the calls of a test file saved with Windows line endings and a byte-order mark") as self:
    with before.all:
        fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF})
        spec = fixture.root / "tests/check_spec.py"
        spec.parent.mkdir(parents=True, exist_ok=True)
        spec.write_bytes(("﻿" + _MIXED_SPEC).replace("\n", "\r\n").encode("utf-8"))
        fixture.practice.reading.graph.refresh([str(spec)])
        self.called = TestFileCalls().called(fixture.practice.reading, {"tests/check_spec.py": text_at(spec)})

    with it("should find what the code outside its functions calls"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Shelf", "count")))

    with it("should not walk the code of its functions again"):
        expect([(member.get_fact("owner"), member.name) for member in self.called]).not_to(contain(("Cart", "total")))


# Card 62a0e1cfa506: the first check after a cdd server starts walked the code of every test file again, 1,207 of them
# in this repository and about 15 s, because no saved graph kept what each calls. Clean Engineering's root keeps them
# with the graph, by each test file's text, so a graph opened from its saved file walks only the test files changed since.
with description("the calls of test files kept with the saved graph, taken back by a graph opened from it") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/shelf.py": _SHELF, **_TESTS})
        # The graph opened the one way, by names, its files opened as views open them, the calls of its test files worked
        # out on it, then saved, as a cdd server leaves it before a restart.
        named = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        named.load_json(self.fixture.root)
        named.reads.open_files([self.fixture.root / path for path in ("shop/cart.py", "shop/shelf.py", *_TESTS)])
        TestFileCalls().called(named.practices.named("clean_engineering").reading, _TESTS)
        named.save_json()
        opened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        opened.load_json(self.fixture.root)
        reading = opened.practices.named("clean_engineering").reading
        self.walked: list[str] = []
        walk = reading.code_index.file
        self.calls = TestFileCalls()
        with patch.object(reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1]):
            self.called = self.calls.called(reading, {**_TESTS, "tests/shelf_spec.py": _SHELF_SPEC + "Shelf().count()\n"})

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
_TOOL_SPEC = "from kit.tool import Tool\n\nTool().use()\n"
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
        reading.graph.reads.refresh([str(shelf)], checks=False)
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


# Card 2e5e57d6ef1e: a body written again keeps the walk, and a signature changed under a chained call walks the file again,
# since the call after the dot is looked up on the class the member before it returns.
_BASKET = "class Basket:\n    def first(self) -> int:\n        return 1\n"
_CRATE = "class Crate:\n    def first(self) -> int:\n        return 2\n"
_STORE_BASKET = "from shop.basket import Basket\n\n\nclass Store:\n    def items(self) -> Basket:\n        return Basket()\n"
_STORE_CRATE = "from shop.crate import Crate\n\n\nclass Store:\n    def items(self) -> Crate:\n        return Crate()\n"
_STORE_SPEC = "from shop.store import Store\n\nStore().items().first()\n"
_STORE_SOURCES = {"shop/basket.py": _BASKET, "shop/crate.py": _CRATE, "shop/store.py": _STORE_BASKET, "tests/store_spec.py": _STORE_SPEC}
_CART_TOTAL_CALLS_COUNT = "class Cart:\n    def total(self) -> int:\n        return self.count()\n\n    def count(self) -> int:\n        return 1\n"

with description("the calls of test files kept across a refresh that changes the signature or the body of a member they call") as self:
    with before.all:
        self.fixture = practice_from_files(_STORE_SOURCES)
        self.reading = self.fixture.practice.reading
        self.tests = {"tests/store_spec.py": _STORE_SPEC}
        self.calls = TestFileCalls()
        self.calls.called(self.reading, self.tests)
        self.walked: list[str] = []

    def refreshed_with(self, name: str, text: str) -> list:
        path = self.fixture.root / name
        path.write_text(text, encoding="utf-8")
        self.reading.graph.refresh([str(path)])
        self.walked.clear()
        walk = self.reading.code_index.file
        with patch.object(self.reading.code_index, "file", lambda file: (self.walked.append(file), walk(file))[1]):
            return self.calls.called(self.reading, self.tests)

    with context("whose return type changes under a chained call"):
        with before.all:
            self.called = self.refreshed_with("shop/store.py", _STORE_CRATE)

        with it("should walk the test file again"):
            expect(self.walked).to(contain("tests/store_spec.py"))

        with it("should call the member of the class returned now"):
            expect([(member.get_fact("owner"), member.name) for member in self.called]).to(contain(("Crate", "first")))

    with context("whose body now calls another member"):
        with before.all:
            self.cart = practice_from_files({"shop/cart.py": _CART, "tests/cart_spec.py": _CART_SPEC})
            self.cart_reading = self.cart.practice.reading
            self.cart_calls = TestFileCalls()
            self.cart_calls.called(self.cart_reading, {"tests/cart_spec.py": _CART_SPEC})
            path = self.cart.root / "shop/cart.py"
            path.write_text(_CART_TOTAL_CALLS_COUNT, encoding="utf-8")
            self.cart_reading.graph.refresh([str(path)])
            self.cart_walked: list[str] = []
            walk = self.cart_reading.code_index.file
            with patch.object(self.cart_reading.code_index, "file", lambda file: (self.cart_walked.append(file), walk(file))[1]):
                self.cart_called = self.cart_calls.called(self.cart_reading, {"tests/cart_spec.py": _CART_SPEC})

        with it("should not walk the test file again, since it calls the member it called"):
            expect(self.cart_walked).not_to(contain("tests/cart_spec.py"))

        with it("should keep the member the test file calls among the nodes read again"):
            total = next(member for member in self.cart_called if member.name == "total")
            expect(self.cart_reading.in_graph.node(total.node_id)).to(be(total))


# Card bdf717056bba, B: a refresh that only rewrote a body worked out the name of every class and module function the
# graph holds, 0.27 s of the TDD overlay's 0.43 s on this repository, to weigh the test files no walk was kept for, though
# no name came or went and none of those files was read again. Only a test file the refresh named is weighed by its words.
_NOTE_SPEC = "print('no class named')\n"

with description("the calls of test files kept through a refresh that rewrites the body of a member they call, beside a test file naming no class") as self:
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART_WITH_COUNT, "tests/cart_spec.py": _CART_SPEC, "tests/note_spec.py": _NOTE_SPEC})
        self.reading = self.fixture.practice.reading
        self.calls = TestFileCalls()
        self.calls.called(self.reading, {"tests/cart_spec.py": _CART_SPEC, "tests/note_spec.py": _NOTE_SPEC})
        cart = self.fixture.root / "shop/cart.py"
        cart.write_text(_CART_TOTAL_CHANGED, encoding="utf-8")
        self.reading.graph.refresh([str(cart)])

    def kept_through(self, tests: dict[str, str], named: set[str]) -> tuple[bool, int]:
        asked: list[int] = []
        names_held = TestFileCalls._names_held
        with patch.object(TestFileCalls, "_names_held", lambda calls, clean: (asked.append(1), names_held(calls, clean))[1]):
            kept = self.calls.kept_through(self.reading, tests, named)
        return kept, len(asked)

    with context("that named only the code file"):
        with it("should keep every walk without working out the names the graph holds"):
            expect(self.kept_through({"tests/cart_spec.py": _CART_SPEC, "tests/note_spec.py": _NOTE_SPEC}, {"shop/cart.py"})).to(equal((True, 0)))

    with context("that named the test file, which now names the class"):
        with it("should walk it"):
            named = {"tests/note_spec.py": "from shop.cart import Cart\n\nCart().total()\n"}
            expect(self.kept_through({"tests/cart_spec.py": _CART_SPEC, **named}, {"tests/note_spec.py"})[0]).to(be(False))
