"""A class moved to another code file by ooad-class.move_to, made on the shared example of a class's facts with one more
file that imports two of its classes: its declaration goes there with the imports it reads, every file that imported it
imports it from there, its card goes to the model document of its new folder, and the knowledge graph holds what a
read of the files then gives (card fd950eebb615)."""

from mamba import description, context, it, before
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK_CARD, FILES, LEDGER, SHOP_CARD, TILL, Fact, FactsEdited, ShopOnGraph, refusal_of
from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.class_move import ClassMove

_LEDGER, _JOURNAL, _SHELF, _DRAWER = "shop/ledger", "shop/journal", "shop/shelf", "till/drawer"
_REPORT = "desk/report.py"
_FILES = {
    **FILES,
    _REPORT: "from shop.ledger import Journal, Ledger\n\n\ndef pages_of(journal: Journal, ledger: Ledger) -> int:\n    return journal.pages + len(ledger.entries)\n",
}

# Journal to a file of its own in its module, then Ledger, which a function left in its file reads, to another module.
MOVES = (
    Fact("a class moved to a file of its own in its module", _JOURNAL, "move_to", {"to": "shop/journal.py"},
         {"shop/journal.py": "class Journal:\n    pages: int = 0\n\n    def turn(self) -> None:\n        self.pages += 1\n",
          _REPORT: "from shop.ledger import Ledger\nfrom shop.journal import Journal\n", SHOP_CARD: "## Journal\n"},
         {LEDGER: "class Journal"}),
    Fact("a class moved to another module's folder", _LEDGER, "move_to", {"to": "desk"},
         {"desk/ledger.py": 'class Ledger:\n    """Keeps what was sold."""\n', DESK_CARD: "## Ledger\n\nKeeps what was sold.\n",
          LEDGER: "from desk.ledger import Ledger\n", _REPORT: "from desk.ledger import Ledger\nfrom shop.journal import Journal\n"},
         {LEDGER: "class Ledger", SHOP_CARD: "## Ledger"}),
)


with description("a class moved to another file"):
    with context("each moved by its tool, named by the class's card"):
        with before.all:
            self.edited = FactsEdited(MOVES, {"shop": SHOP_CARD}, _FILES)

        with it("should move its declaration and its card, and import it from there wherever it was imported"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("each moved by its tool, named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(MOVES, {"shop": LEDGER}, _FILES)

        with it("should move its declaration and its card, and import it from there wherever it was imported"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("that cannot be moved there"):
        with before.all:
            self.refused = {
                "to a file of another language": refusal_of("move_to", _SHELF, LEDGER, _FILES, to=TILL),
                "to a folder that is not there": refusal_of("move_to", _SHELF, LEDGER, _FILES, to="nowhere"),
                "to a file declaring a class of its name": refusal_of("move_to", _SHELF, LEDGER, {**_FILES, "desk/shelf.py": "class Shelf:\n    pass\n"}, to="desk"),
                "with a card, where no model document is": refusal_of("move_to", _SHELF, LEDGER, _FILES, to="shelf.py"),
                "declared in TypeScript": refusal_of("move_to", _DRAWER, TILL, _FILES, to="desk"),
            }

        with it("should be refused by name, with every file as it was"):
            expect(list(self.refused.values())).to(equal([("ClassNotMovable", True)] * 5))

    with context("checked and not made yet"):
        with before.all:
            shop = ShopOnGraph(_FILES)
            move = ClassMove(OoadClass.from_graph_node(shop.node(_LEDGER), shop.practice, LEDGER), "desk").checked()
            self.named = move.files
            self.unchanged = all(shop.text_of(file) == text for file, text in _FILES.items())
            move.made()
            self.written_besides = [file for file, text in _FILES.items() if file not in self.named and shop.text_of(file) != text]
            shop.removed()

        with it("should name each file its making then writes"):
            expect((self.unchanged, sorted(self.named), self.written_besides)).to(equal((True, sorted([LEDGER, "desk/ledger.py", _REPORT, SHOP_CARD, DESK_CARD]), [])))
