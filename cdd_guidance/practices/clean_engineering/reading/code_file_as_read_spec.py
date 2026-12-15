"""A class's members read again from the code that declares it, once an edit wrote the code's lines, as a read of the
code holds them (*CodeFileAsRead*, *MovedInGraph* ``parts_read_again``): the graph takes a member taken off or renamed
in code from the code itself, never by an edit of its own (card 71437f4927ee)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.moved_in_graph import MovedInGraph

_CARD = "# shop\n"
# The ledger's card, which declares an operation close the code does not, so the class keeps a member another file gives.
_SHOP_MODEL = "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n+ close(): None\n"
_CODE = "shop/ledger.py"
_LEDGER = (
    "class Ledger:\n"
    "    def record(self, entry: str) -> str:\n"
    "        return entry\n"
    "\n"
    "    def settle(self, amount: int) -> int:\n"
    "        return amount\n"
    "\n"
    "    def audit(self) -> None:\n"
    "        pass\n"
)
_FILES = {"shop/.context/module-context.md": _CARD, "shop/.context/shop-model.md": _SHOP_MODEL}


def _members(fixture: object) -> list[tuple]:
    """The kind, name, file and first line of each member under the code's class Ledger, in the order the graph holds
    them."""
    nodes = fixture.practice.reading.in_graph
    ledger = next(node for node in nodes.nodes("OoadClass") if node.name == "Ledger")
    return [(child.type, child.name, child.source.file, child.source.start_line) for child in nodes.edge_index.direct_children(ledger)]


def _read_again_after(code: str) -> object:
    """The fixture of the ledger's code, its code then written as code and its members read again from it."""
    fixture = practice_from_files({**_FILES, _CODE: _LEDGER})
    (fixture.root / _CODE).write_text(code, encoding="utf-8")
    nodes = fixture.practice.reading.in_graph
    ledger = next(node for node in nodes.nodes("OoadClass") if node.name == "Ledger")
    fixture.taken = MovedInGraph(nodes, _CODE).parts_read_again(ledger, ("Property", "Operation"))
    return fixture


with description("a class's members read again from the code that declares it"):
    with description("that took off an operation"):
        with before.all:
            self.code = _LEDGER.replace("    def settle(self, amount: int) -> int:\n        return amount\n\n", "")
            self.fixture = _read_again_after(self.code)

        with it("should be taken"):
            expect(self.fixture.taken).to(equal(True))

        with it("should hold the members a read of the code holds now, in its order"):
            expect(_members(self.fixture)).to(equal(_members(practice_from_files({**_FILES, _CODE: self.code}))))

    # A class whose own line came to stand further down was taken as a part of itself, so a walk up its parents never
    # ended (card 33c0429ed024).
    with description("that a person wrote lines above, the graph not told"):
        with before.all:
            self.fixture = _read_again_after(f"import os\n\n\n{_LEDGER}")

        with it("should not be taken"):
            expect(self.fixture.taken).to(equal(False))

        with it("should hold the members it held"):
            expect(_members(self.fixture)).to(equal(_members(practice_from_files({**_FILES, _CODE: _LEDGER}))))

    with description("that renamed an operation"):
        with before.all:
            self.code = _LEDGER.replace("def settle(", "def pay(")
            self.fixture = _read_again_after(self.code)

        with it("should hold the members a read of the code holds now, in its order"):
            expect(_members(self.fixture)).to(equal(_members(practice_from_files({**_FILES, _CODE: self.code}))))

        with it("should keep the member its card alone declares after the code's members"):
            expect([name for _, name, _, _ in _members(self.fixture)][-1]).to(equal("close"))
