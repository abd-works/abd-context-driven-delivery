"""A class and its members renamed by ooad-class.rename and ooad-class.rename_member, made on the shared example of a
class's facts with two more files that name them: a class that imports the class and calls its members, and a function
that imports it with another class and reads their fields. Every line of another file that imports or calls what was
renamed writes the new name, and the knowledge graph holds what a read of the files then gives (card 971e99fb3a85)."""

from mamba import description, context, it, before
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import FILES, LEDGER, SHOP_CARD, TILL, TILL_CARD, Fact, FactsEdited, ShopOnGraph

_LEDGER, _JOURNAL, _TILL = "shop/ledger", "shop/journal", "till/till"
_CLERK, _REPORT = "desk/clerk.py", "desk/report.py"
# Files naming a class in each way that a rename must tell apart: by another name, another class called by its name,
# imported and never used, used where no class is, and reached through its module; then a script's.
_ALIASED, _OTHER, _UNUSED, _LOOSE, _THROUGH, _SCRIPT = "desk/aliased.py", "desk/other.py", "desk/unused.py", "desk/loose.py", "desk/through.py", "till/shop.ts"
# A class calling two objects' operations of one name on one line, beside a comment, a string, a keyword and a function
# of that name.
_PAIR = "desk/pair.py"
_FILES = {
    **FILES,
    _CLERK: "from shop.ledger import Ledger\n\n\nclass Clerk:\n    def __init__(self, ledger: Ledger) -> None:\n        self.ledger = ledger\n\n"
            "    def sell(self, entry: str) -> str:\n        return self.ledger.record(entry)\n\n    def count(self) -> int:\n        return Ledger.empty().total\n",
    _REPORT: "from shop.ledger import Journal, Ledger\n\n\ndef pages_of(journal: Journal, ledger: Ledger) -> int:\n    return journal.pages + len(ledger.entries)\n",
    _ALIASED: "from shop.ledger import Ledger as Kept\n\n\nclass Aliased:\n    def made(self, Ledger: int) -> Kept:\n        return Kept.empty()\n",
    _OTHER: "from shop.ledger import Shelf as Ledger\n\n\nclass Other:\n    def made(self) -> Ledger:\n        return Ledger()\n",
    _UNUSED: '"""Passes the ledger on."""\n\nfrom shop.ledger import Ledger\n\n__all__ = ["Ledger"]\n',
    _LOOSE: 'from desk.unused import Ledger\n\n\ndef opened(old: "Ledger | None") -> Ledger:\n    """A Ledger."""\n    return old or Ledger([])  # a new Ledger\n',
    _THROUGH: "from shop import ledger\n\n\ndef opened() -> ledger.Ledger:\n    return ledger.Ledger.empty()\n",
    _SCRIPT: "import { Drawer, Till } from './till';\n\n// A Till.\nexport function opened(owner: string): Till {\n  return new Till(owner || 'Till');\n}\n",
    _PAIR: "from shop.ledger import Ledger\n\n\ndef record(entry: str) -> str:\n    return entry\n\n\nclass Tape:\n    def record(self, entry: str) -> str:\n        return entry\n\n\n"
           "class Pair:\n    def __init__(self, ledger: Ledger, tape: Tape) -> None:\n        self.ledger = ledger\n        self.tape = tape\n\n"
           "    def both(self, entry: str) -> str:\n        return self.tape.record(entry) or self.ledger.record(entry)  # not tape.record\n\n"
           '    def told(self, entry: str) -> str:\n        return self.ledger.record(entry) + "self.ledger.record"\n\n'
           "    def twice(self, entry: str) -> str:\n        return self.ledger.record(self.ledger.record(entry))\n\n"
           "    def loose(self, entry: str) -> str:\n        return self.ledger.record(entry=record(entry), record=True)\n",
}

# An operation another file's class calls, a field another file's function and its own class read, then the class itself.
RENAMES = (
    Fact("an operation another file calls", _LEDGER, "rename_member", {"member": f"{_LEDGER}/record", "name": "keep"},
         {_CLERK: "return self.ledger.keep(entry)", SHOP_CARD: "+ keep(entry: str): str"},
         {_CLERK: ".record("}),
    Fact("an operation a line calls beside another object's of its name", _LEDGER, "rename_member", {"member": f"{_LEDGER}/keep", "name": "enter"},
         {_PAIR: "return self.tape.record(entry) or self.ledger.enter(entry)  # not tape.record\n"}),
    Fact("an operation whose line writes its name in a string", _LEDGER, "rename_member", {"member": f"{_LEDGER}/enter", "name": "note"},
         {_PAIR: 'return self.ledger.note(entry) + "self.ledger.record"\n'}),
    Fact("an operation called twice on one line", _LEDGER, "rename_member", {"member": f"{_LEDGER}/note", "name": "put"},
         {_PAIR: "return self.ledger.put(self.ledger.put(entry))\n"}),
    Fact("an operation whose line calls a function and passes an argument of its name", _LEDGER, "rename_member", {"member": f"{_LEDGER}/put", "name": "keep"},
         {_PAIR: "return self.ledger.keep(entry=record(entry), record=True)\n"}),
    Fact("a field another file and its own class read", _JOURNAL, "rename_member", {"member": f"{_JOURNAL}/pages", "name": "leaves"},
         {_REPORT: "return journal.leaves + len(", LEDGER: "self.leaves += 1", SHOP_CARD: "+ leaves: int"},
         {_REPORT: "journal.pages", LEDGER: "self.pages"}),
    Fact("a class other files import", _LEDGER, "rename", {"name": "Book"},
         {_CLERK: "from shop.ledger import Book\n", _REPORT: "from shop.ledger import Journal, Book\n\n\ndef pages_of(journal: Journal, ledger: Book)",
          SHOP_CARD: "## Book", LEDGER: "def audit(ledger: Book)", _ALIASED: _FILES[_ALIASED].replace("import Ledger", "import Book"), _OTHER: _FILES[_OTHER],
          _UNUSED: '"""Passes the ledger on."""\n\nfrom shop.ledger import Book\n\n__all__ = ["Book"]\n', _THROUGH: "def opened() -> ledger.Book:\n    return ledger.Book.empty()\n",
          _LOOSE: 'from desk.unused import Book\n\n\ndef opened(old: "Book | None") -> Book:\n    """A Ledger."""\n    return old or Book([])  # a new Ledger\n'},
         {_CLERK: "Ledger", _REPORT: "Ledger"}),
    Fact("a class a script imports", _TILL, "rename", {"name": "Register"},
         {_SCRIPT: "import { Drawer, Register } from './till';\n\n// A Till.\nexport function opened(owner: string): Register {\n  return new Register(owner || 'Till');\n}\n"}),
)


def _of_other_files(held: list[tuple]) -> list[tuple]:
    """What the graph holds of each node read from a file other than the one declaring the renamed classes, which the
    graph takes the rename of itself."""
    return [each for each in held if each[2] not in (LEDGER, TILL)]


def _refused_once_broken(named_by: str) -> tuple[str, bool]:
    """The failure a rename of the class is refused with, named by the file named_by, once a file importing it was left
    half written by hand, and whether every file is as it was."""
    shop = ShopOnGraph(_FILES)
    (shop.root / _REPORT).write_text(f"{_FILES[_REPORT]}def opened(:\n", encoding="utf-8", newline="\n")
    before = {file: shop.text_of(file) for file in _FILES}
    try:
        shop.edited(OoadClass, _LEDGER, named_by, "rename", {"name": "Book"})
    except Exception as refused:  # noqa: BLE001 - the spec asks which failure it is
        return type(refused).__name__, before == {file: shop.text_of(file) for file in _FILES}
    finally:
        shop.removed()
    return "", False


with description("a class or a member renamed where other files name it"):
    with context("each renamed by its tool, named by the class's card"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": SHOP_CARD, "till": TILL_CARD}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each other file gives"):
            expect(_of_other_files(self.edited.held)).to(equal(_of_other_files(self.edited.read_afresh)))

    with context("each renamed by its tool, named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": LEDGER, "till": TILL}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each other file gives"):
            expect(_of_other_files(self.edited.held)).to(equal(_of_other_files(self.edited.read_afresh)))

    with context("that the code cannot be followed to"):
        with before.all:
            self.refused = [_refused_once_broken(file) for file in (SHOP_CARD, LEDGER)]

        with it("should be refused by name, with every file as it was"):
            expect(self.refused).to(equal([("UnreadableSource", True)] * 2))
