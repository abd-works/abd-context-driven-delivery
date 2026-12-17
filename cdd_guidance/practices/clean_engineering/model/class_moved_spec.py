"""A class moved to another code file by ooad-class.move_to, made on the shared example of a class's facts with one more
file that imports two of its classes: its declaration goes there with the imports it reads, every file that imported it
imports it from there, its card goes to the model document of its new folder, and the knowledge graph holds what a
read of the files then gives (card fd950eebb615)."""

from mamba import after, before, context, description, it
from expects import contain, equal, expect

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK_CARD, FILES, LEDGER, SHOP_CARD, TILL, TILL_CARD, Fact, FactsEdited, ShopOnGraph, refusal_of, refused_with
from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.class_move import ClassMove
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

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

# A spec and a package that import a class, one that never uses it, and a file the class is moved to that imports it.
_REPORT_SPEC, _PACKAGE, _AUDIT = "desk/report_spec.py", "shop/__init__.py", "desk/audit.py"
_IMPORTED = {
    **_FILES,
    _REPORT_SPEC: "from mamba import description, it\n\nfrom shop.ledger import Ledger\n\nwith description(\"a ledger\"):\n    with it(\"should open\"):\n        assert Ledger([]).total == 0\n",
    _PACKAGE: "from shop.ledger import Ledger\n",
    _AUDIT: "from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n    from shop.ledger import Ledger\n\n\ndef audited(ledger: \"Ledger\") -> int:\n    return ledger.total\n",
}
MOVED_TOGETHER = (
    Fact("a class a spec, its package and its new file import", _LEDGER, "move_to", {"to": _AUDIT},
         {_REPORT_SPEC: "from desk.audit import Ledger\n", _PACKAGE: "from desk.audit import Ledger\n", LEDGER: "from desk.audit import Ledger\n", _AUDIT: "    return ledger.total\n\n\nclass Ledger:\n"},
         {_AUDIT: "import Ledger"}),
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

    with context("that specs, its package and the file it goes to import"):
        with before.all:
            self.edited = FactsEdited(MOVED_TOGETHER, {"shop": LEDGER}, _IMPORTED)

        with it("should be imported from its new file by each, and by its new file no more"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of the files gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("that is the only one its file declares"):
        with before.all:
            shop = ShopOnGraph({**_FILES, "till/coin.py": '"""A coin."""\n\nimport enum\n\n\nclass Coin:\n    pass\n'})
            shop.edited(OoadClass, "till/coin", "till/coin.py", "move_to", {"to": "desk/coin.py"})
            self.left = [file for file in ("till/coin.py", "desk/coin.py") if (shop.root / file).is_file()]
            shop.removed()

        with it("should leave no file behind"):
            expect(self.left).to(equal(["desk/coin.py"]))

    with context("that another file could no longer reach, or that would stop a file from loading"):
        with before.all:
            through = {**_FILES, "desk/through.py": "from shop import ledger\n\n\ndef opened() -> None:\n    return ledger.Ledger.empty()\n"}
            held = {**_FILES, "desk/audit.py": "from shop.ledger import Ledger\n\n\nclass Audit(Ledger):\n    pass\n"}
            ring = {**_FILES, LEDGER: FILES[LEDGER].replace('        return Ledger([])\n', '        return Ledger([audit(None)])\n')}
            self.refused = [
                refused_with("move_to", _LEDGER, LEDGER, through, to="desk"),
                refused_with("move_to", _LEDGER, LEDGER, held, to=_AUDIT),
                refused_with("move_to", _LEDGER, LEDGER, ring, to="desk"),
                refused_with("move_to", "till/safe", TILL_CARD, {**_FILES, TILL_CARD: f"{FILES[TILL_CARD]}\n## Safe\n\n------\n+ code: string\n----\n"}, to="desk"),
            ]

        with it("should be refused, saying why, with every file as it was"):
            expect([(str(refused), is_as_it_was) for refused, is_as_it_was in self.refused]).to(equal([
                ("Ledger cannot be moved to desk: its module is named in front of it in desk/through.py line 5; import the class by its name there first", True),
                ("Ledger cannot be moved to desk/audit.py: desk/audit.py reads it as it loads, before the end of the file, where its declaration goes", True),
                ("Ledger cannot be moved to desk: shop/ledger.py would import it from desk/ledger.py, which loads shop/ledger.py (desk/ledger.py, shop/ledger.py), so neither file would load", True),
                ("Safe cannot be moved to desk: no code declares it, so there is no declaration to move", True),
            ]))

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

    # Card 4f2106e4bc60: the knowledge graph names a class by its module and its name, so a class moved to a module
    # another file of which declares a class of its name would stand at that class's path.
    with context("to a module another file of which declares a class of its name"):
        with before.all:
            project = EditedProject({**_FILES, "desk/rack.py": "class Shelf:\n    pass\n"})
            was = project.texts
            self.refused = project.refusal("ooad-class.move_to", file=LEDGER, read_path=_SHELF, to="desk")
            self.is_as_it_was = project.texts == was

        with after.all:
            projects_closed()

        with it("should be refused, naming the class already there"):
            expect(self.refused).to(contain("NodeNotMovable", "already holds desk/shelf"))

        with it("should leave every file as it was"):
            expect(self.is_as_it_was).to(equal(True))

    # Card 2f2d22bae63b: the path a move gives a class is read from the folder it goes in, as a read of the code places
    # it, not guessed from the first class the graph holds there; a folder holding no class was not checked at all.
    with context("to a folder holding no class, beside a package of its name"):
        with before.all:
            project = EditedProject({**_FILES, "desk/drawers/count.py": "def count() -> int:\n    return 0\n", "desk/drawers/shelf/stock.py": "def stocked() -> bool:\n    return True\n"})
            was = project.texts
            self.refused = project.refusal("ooad-class.move_to", file=LEDGER, read_path=_SHELF, to="desk/drawers")
            self.is_as_it_was = project.texts == was

        with after.all:
            projects_closed()

        with it("should be refused, naming the package already there"):
            expect(self.refused).to(contain("NodeNotMovable", "already holds desk/drawers/shelf"))

        with it("should leave every file as it was"):
            expect(self.is_as_it_was).to(equal(True))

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


with description("a class moved away that alone needed what its file imports"):
    with before.all:
        cards = {f"{module}/.context/module-context.md": f"# {module}\n" for module in ("shop", "desk")}
        bolt, self.differences = "from shop.coin import Coin\n\n\nclass Bolt:\n    coin: Coin\n", []
        for beside in ("", "\n\nclass Pin:\n    size: int = 0\n"):
            project = EditedProject({**cards, "shop/coin.py": "class Coin:\n    pass\n", "shop/parts/__init__.py": "", "desk/clerk.py": "", "shop/parts/bolt.py": bolt + beside})
            project.call("ooad-class.move_to", file="shop/parts/bolt.py", read_path="shop/parts/bolt", to="desk/bolt.py")
            self.differences.append(project.differences)

    with after.all:
        projects_closed()

    with it("should leave its folder depending on that no more, whether the file is gone or holds another class"):
        expect(self.differences).to(equal([set(), set()]))
