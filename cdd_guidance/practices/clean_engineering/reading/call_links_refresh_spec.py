"""The calls a refresh links: only the members of the classes it read again, and of the classes whose files name
something those classes declare, so a refresh of one file in a graph of many classes works out the reach of a handful
of members, not of every member the graph holds (#124), and leaves the same calls a whole read leaves."""

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n"
_TILL = "from shop.cart import Cart\n\n\nclass Till:\n    def charge(self, cart: Cart) -> int:\n        return cart.total()\n"
# Seed: classes that name nothing of Cart's, each with one member of its own.
_UNRELATED = {f"shop/shelf_{number}.py": f"class Shelf{number}:\n    def stock(self) -> int:\n        return {number}\n" for number in range(8)}


def _invokes(practice) -> list:
    """Each invokes edge the practice holds, by its caller's and callee's names."""
    in_graph = practice.reading.in_graph
    return sorted((edge.parent.name, edge.child.name) for edge in in_graph.edge_index.of("invokes"))


with description("the calls a refresh of one file links"):
    with before.all:
        self.fixture = practice_from_files({"shop/cart.py": _CART, "shop/till.py": _TILL, **_UNRELATED})
        self.whole = _invokes(self.fixture.practice)
        self.reached: list[str] = []
        self.original = CodeFile.reach_of
        reached, original = self.reached, self.original

        def counting(code_file, span):
            reached.append(code_file.relative)
            return original(code_file, span)

        CodeFile.reach_of = counting
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
        CodeFile.reach_of = self.original

    with after.all:
        CodeFile.reach_of = self.original

    with context("in a graph of many classes"):
        with it("should work out the reach of the members of the file read again and of the files that name its class"):
            expect(sorted(set(self.reached))).to(equal(["shop/cart.py", "shop/till.py"]))

        with it("should leave the calls a whole read links"):
            expect(_invokes(self.fixture.practice)).to(equal(self.whole))
