"""The specs a refresh links again: only those it read again, those whose observations reached a node it dropped, and
those naming what it changed or test support whose calls it changed, so a refresh of one file in a graph of many specs
links a handful of specs, not every spec the graph holds, and leaves the links a whole read leaves."""

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.bdd.model import graph_reading
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def add(self, item: str) -> None:\n        pass\n"
_SHELF = "class Shelf:\n    def count(self) -> int:\n        total = 2\n        return total\n"
# Seed: a spec with a helper of its own, whose name another spec uses for a call of its own.
_CART_SPEC = (
    "from mamba import description, it\n\nfrom src.shop.cart import Cart\n\n\ndef count():\n    return Cart().total()\n\n\n"
    "with description('a cart'):\n    with it('should total one'):\n        count()\n"
)
_SHELF_SPEC = (
    "from mamba import description, it\n\nfrom src.shop.shelf import Shelf\n\n"
    "with description('a shelf'):\n    with it('should count its total'):\n        Shelf().count()\n"
)
_CART_EXAMPLES = "from src.shop.cart import Cart\n\n\ndef check_cart():\n    Cart().total()\n"
_CHECKED_CART_SPEC = (
    "from mamba import description, it\n\nfrom src.checks.cart_examples import check_cart\n\n"
    "with description('a checked cart'):\n    with it('should check out'):\n        check_cart()\n"
)
# Test support that names the cart but calls only the shelf, and a spec using it: a refresh of the cart leaves its calls
# as they were.
_SHELF_EXAMPLES = (
    "from src.shop.cart import Cart\nfrom src.shop.shelf import Shelf\n\n\ndef shelved():\n    return Shelf().count()\n\n\n"
    "def carted() -> Cart:\n    return Cart\n"
)
_SHELVED_SPEC = (
    "from mamba import description, it\n\nfrom src.checks.shelf_examples import shelved\n\n"
    "with description('a shelved count'):\n    with it('should count the shelf'):\n        shelved()\n"
)
_FILES = {
    "src/shop/cart.py": _CART,
    "src/shop/shelf.py": _SHELF,
    "src/shop/cart_spec.py": _CART_SPEC,
    "src/shop/shelf_spec.py": _SHELF_SPEC,
    "src/checks/cart_examples.py": _CART_EXAMPLES,
    "src/shop/checked_cart_spec.py": _CHECKED_CART_SPEC,
    "src/checks/shelf_examples.py": _SHELF_EXAMPLES,
    "src/shop/shelved_spec.py": _SHELVED_SPEC,
}


def _observation_links(graph: Graph) -> list:
    """Each edge from a spec's blocks to the code, by the block's file and name and the member's name."""
    in_graph = graph.practices.named("bdd").reading.in_graph
    return sorted((edge.kind, edge.parent.source.file, edge.parent.name, edge.child.name) for edge in in_graph.edge_index.of() if edge.kind in ("invokes", "alignsWith"))


def _invoked_by(graph: Graph) -> list:
    """Each member's invokedBy edge back to a spec's block, by the member's name and the block's file and name."""
    in_graph = graph.practices.named("clean_engineering").reading.in_graph
    return sorted((edge.parent.name, edge.child.source.file, edge.child.name) for edge in in_graph.edge_index.of("invokedBy"))


def _whole(files: dict[str, str]) -> Graph:
    """The graph a whole read of files builds."""
    return RuleFixture(Bdd, files, beside=(CleanEngineering,)).practice.reading.graph


class _CountedLinks:
    """The spec files the observation links link, counted while the count runs."""

    def __init__(self) -> None:
        self.files: list[str] = []
        self._original = graph_reading._SpecLinks.link

    def start(self) -> None:
        files, original = self.files, self._original

        def counting(spec_links):
            files.append(spec_links._nodes[0].source.file)
            return original(spec_links)

        graph_reading._SpecLinks.link = counting

    def stop(self) -> None:
        graph_reading._SpecLinks.link = self._original


with description("the specs a refresh of one code file links"):
    with before.all:
        self.fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        self.whole = _observation_links(self.graph)
        self.whole_invoked_by = _invoked_by(self.graph)
        self.counted = _CountedLinks()
        self.counted.start()
        self.graph.refresh([str(self.fixture.root / "src/shop/cart.py")])
        self.counted.stop()

    with after.all:
        self.counted.stop()

    # Card 2f5349326f11: a spec whose observations reached the file was linked again because each member read again
    # lost its invokedBy edge back to the observation; the refresh now makes that edge again from the member read again
    # under the same identity, as it leads the observation's invokes edge to it.
    with context("whose names other specs use for things of their own, and test support names but calls nothing of"):
        with it("should link no spec, those whose observations reached the file keeping their links to its members read again"):
            expect(sorted(set(self.counted.files))).to(equal([]))

        with it("should leave the links a whole read links"):
            expect(_observation_links(self.graph)).to(equal(self.whole))

        with it("should leave each member invokedBy the blocks a whole read links"):
            expect(_invoked_by(self.graph)).to(equal(self.whole_invoked_by))


# Card bdf717056bba: a refresh that changed no name asked the text of every spec the graph held, to find those naming a
# changed name: 1,561 texts and most of a second of a refresh of graph_manifest.py.
with description("the specs a refresh of one spec that changes no name asks the text of"):
    with before.all:
        from unittest.mock import patch

        from cdd_guidance.practices.clean_engineering.reading.code_file import MemberAnswers

        fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
        graph = fixture.practice.reading.graph
        shelf_spec = fixture.root / "src/shop/shelf_spec.py"
        shelf_spec.write_text(_SHELF_SPEC + "\n# a comment\n", encoding="utf-8")
        self.asked: list[str] = []
        asked, original = self.asked, MemberAnswers.text_of

        def counting(answers, relative):
            asked.append(relative)
            return original(answers, relative)

        with patch.object(MemberAnswers, "text_of", counting):
            graph.refresh([str(shelf_spec)])

    with it("should ask the text of no other spec"):
        expect(sorted({file for file in self.asked if file.endswith("_spec.py") and file != "src/shop/shelf_spec.py"})).to(equal([]))


with description("the specs a refresh of test support links"):
    with before.all:
        self.fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        changed = _CART_EXAMPLES.replace("Cart().total()", "Cart().add('tea')")
        (self.fixture.root / "src/checks/cart_examples.py").write_text(changed, encoding="utf-8")
        self.graph.refresh([str(self.fixture.root / "src/checks/cart_examples.py")])
        self.fresh = _whole({**_FILES, "src/checks/cart_examples.py": changed})

    with context("that now calls another member of the code"):
        with it("should link the spec that calls it as a fresh build links it"):
            expect(_observation_links(self.graph)).to(equal(_observation_links(self.fresh)))

    # Card f872a04f3ef5: each member of a test support file read again was taken as calling other members, being a new
    # node, so a refresh of a helper file every spec uses, beside specs of its own, linked again 1,151 of this
    # repository's 1,153 specs.
    with context("that calls what it called before, refreshed beside another spec"):
        with before.all:
            self.fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
            self.graph = self.fixture.practice.reading.graph
            reworded = _CART_EXAMPLES.replace("def check_cart():\n", "def check_cart():\n    \"\"\"Check the cart totals.\"\"\"\n")
            (self.fixture.root / "src/checks/cart_examples.py").write_text(reworded, encoding="utf-8")
            self.counted = _CountedLinks()
            self.counted.start()
            self.graph.refresh([str(self.fixture.root / "src/checks/cart_examples.py"), str(self.fixture.root / "src/shop/shelf_spec.py")])
            self.counted.stop()
            self.fresh = _whole({**_FILES, "src/checks/cart_examples.py": reworded})

        with after.all:
            self.counted.stop()

        with it("should link the other spec alone, the spec that calls it keeping its links"):
            expect(sorted(set(self.counted.files))).to(equal(["src/shop/shelf_spec.py"]))

        with it("should leave the links a fresh build of the files links"):
            expect(_observation_links(self.graph)).to(equal(_observation_links(self.fresh)))


    # A person opens a story on the Graph app's page after a folder of code: BDD, which reads after Stories, is read
    # again, with no code read beside it (card 33c0429ed024).
    with context("whose calls changed, before a refresh that reads no code"):
        with before.all:
            notes = self.fixture.root / "notes.md"
            notes.write_text("# Notes\n", encoding="utf-8")
            self.fixture.practice.reading.may_read = lambda files: True
            self.counted = _CountedLinks()
            self.counted.start()
            self.graph.refresh([str(notes)])
            self.counted.stop()

        with after.all:
            self.counted.stop()

        with it("should link no spec in that refresh"):
            expect(self.counted.files).to(equal([]))


# Card 2f5349326f11: a class that comes to declare a member name another class declares, a total the shelf comes to
# keep beside the cart's, changes nothing a spec calling the cart's total drives, so the spec is not linked again for
# the word; a refresh linked again every spec writing it, most of ten seconds of a refresh of this repository.
_SHELF_TOTALLED = "class Shelf:\n    def count(self) -> int:\n        total = 2\n        return total\n\n    def total(self) -> int:\n        return 3\n"


with description("the specs a refresh links when a class comes to declare a member another class declares"):
    with before.all:
        self.fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        (self.fixture.root / "src/shop/shelf.py").write_text(_SHELF_TOTALLED, encoding="utf-8")
        self.counted = _CountedLinks()
        self.counted.start()
        self.graph.refresh([str(self.fixture.root / "src/shop/shelf.py")])
        self.counted.stop()
        self.fresh = _whole({**_FILES, "src/shop/shelf.py": _SHELF_TOTALLED})

    with after.all:
        self.counted.stop()

    with it("should link no spec, those whose observations reached the shelf keeping their links to its members read again"):
        expect(sorted(set(self.counted.files))).to(equal([]))

    with it("should leave the links a fresh build of the files links"):
        expect(_observation_links(self.graph)).to(equal(_observation_links(self.fresh)))

    with it("should leave each member invokedBy the blocks a fresh build links"):
        expect(_invoked_by(self.graph)).to(equal(_invoked_by(self.fresh)))


# A spec calling a member on a class that declares none of that name, a shelf asked for a total before it keeps one,
# reaches the shelf's new total once it declares one, so the spec is linked again then.
_SHELF_TOTAL_SPEC = (
    "from mamba import description, it\n\nfrom src.shop.shelf import Shelf\n\n"
    "with description('a shelf'):\n    with it('should total its books'):\n        Shelf().total()\n"
)


with description("the specs a refresh links when a class comes to declare a member a spec looked up on it and missed"):
    with before.all:
        files = {**_FILES, "src/shop/shelf_total_spec.py": _SHELF_TOTAL_SPEC}
        self.fixture = RuleFixture(Bdd, files, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        (self.fixture.root / "src/shop/shelf.py").write_text(_SHELF_TOTALLED, encoding="utf-8")
        self.counted = _CountedLinks()
        self.counted.start()
        self.graph.refresh([str(self.fixture.root / "src/shop/shelf.py")])
        self.counted.stop()
        self.fresh = _whole({**files, "src/shop/shelf.py": _SHELF_TOTALLED})

    with after.all:
        self.counted.stop()

    with it("should link the spec that looked the member up"):
        expect("src/shop/shelf_total_spec.py" in self.counted.files).to(equal(True))

    with it("should leave the links a fresh build of the files links"):
        expect(_observation_links(self.graph)).to(equal(_observation_links(self.fresh)))


# Card f872a04f3ef5: each member a spec read again calls lost its invokedBy edge back to the spec's observation, so
# Clean Engineering linked again every call of each file the spec reaches; 185 of the 320 files a refresh of 50 files
# linked again on this repository were such files. The spec's own read makes those edges again.
with description("the code a refresh of a spec links"):
    with before.all:
        self.fixture = RuleFixture(Bdd, _FILES, beside=(CleanEngineering,))
        self.graph = self.fixture.practice.reading.graph
        self.whole_invoked_by = _invoked_by(self.graph)
        self.reached: list[str] = []
        self.original = CodeFile.reach_of
        reached, original = self.reached, self.original

        def counting(code_file, span):
            reached.append(code_file.relative)
            return original(code_file, span)

        CodeFile.reach_of = counting
        self.graph.refresh([str(self.fixture.root / "src/shop/shelf_spec.py")])
        CodeFile.reach_of = self.original

    with after.all:
        CodeFile.reach_of = self.original

    with it("should work out the reach of the spec's own code alone, the code it calls keeping its calls"):
        expect(sorted(set(self.reached))).to(equal(["src/shop/shelf_spec.py"]))

    with it("should leave each member invokedBy the blocks a whole read links"):
        expect(_invoked_by(self.graph)).to(equal(self.whole_invoked_by))


# Seed: test support whose class and operation are declared only later, as when a folder is opened after the specs: a
# spec builds its object, another is handed one by support read before, and a third only writes its operation's name.
_HELD_CART = {
    "src/shop/cart.py": _CART,
    "src/shop/shelf.py": _SHELF,
    "src/checks/held_cart_examples.py": "SIZES = 3\n",
    "src/checks/cart_examples.py": "from src.checks.held_cart_examples import HeldCart\n\n\ndef held() -> HeldCart:\n    return HeldCart()\n",
    "src/shop/built_spec.py": (
        "from mamba import description, it\n\nfrom src.checks.held_cart_examples import HeldCart\n\n"
        "with description('a held cart'):\n    with it('should check out'):\n        HeldCart().checked()\n"
    ),
    "src/shop/handed_spec.py": (
        "from mamba import description, it\n\nfrom src.checks.cart_examples import held\n\n"
        "with description('a cart handed over'):\n    with it('should check out'):\n        held().checked()\n"
    ),
    "src/shop/shelf_spec.py": (
        "from mamba import description, it\n\nfrom src.shop.shelf import Shelf\n\n"
        "with description('a shelf'):\n    with it('should be checked'):\n        checked = Shelf().count()\n"
    ),
}
_HELD_CART_DECLARED = "from src.shop.cart import Cart\n\n\nclass HeldCart:\n    def checked(self) -> int:\n        return Cart().total()\n"


# Card 300fb6bcbc31: opening a folder that holds one mock linked 68 specs of other folders again, for a word such as write.
with description("the specs a read of test support beside them links"):
    with before.all:
        fixture = RuleFixture(Bdd, _HELD_CART, beside=(CleanEngineering,))
        self.graph = fixture.practice.reading.graph
        (fixture.root / "src/checks/held_cart_examples.py").write_text(_HELD_CART_DECLARED, encoding="utf-8")
        self.counted = _CountedLinks()
        self.counted.start()
        self.graph.refresh([str(fixture.root / "src/checks/held_cart_examples.py")])
        self.counted.stop()
        self.fresh = _whole({**_HELD_CART, "src/checks/held_cart_examples.py": _HELD_CART_DECLARED})

    with after.all:
        self.counted.stop()

    with it("should be those that build its object or are handed one, none that only writes its operation's name"):
        expect(sorted(file for file in set(self.counted.files) if file.endswith("_spec.py"))).to(equal(["src/shop/built_spec.py", "src/shop/handed_spec.py"]))

    with it("should leave the links a fresh build of the files links"):
        expect(_observation_links(self.graph)).to(equal(_observation_links(self.fresh)))
