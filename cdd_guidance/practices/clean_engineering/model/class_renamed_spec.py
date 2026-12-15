"""A class and its members renamed by ooad-class.rename and ooad-class.rename_member, made on the shared example of a
class's facts with two more files that name them: a class that imports the class and calls its members, and a function
that imports it with another class and reads their fields. Every line of another file that imports or calls what was
renamed writes the new name, and the knowledge graph holds what a read of the files then gives (card 971e99fb3a85)."""

from mamba import description, context, it, before
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK, DESK_CARD, FILES, LEDGER, SHOP_CARD, TILL, TILL_CARD, Fact, FactsEdited, ShopOnGraph, held_of, refusal_of, refused_with

_LEDGER, _JOURNAL, _TILL = "shop/ledger", "shop/journal", "till/till"
_CLERK, _REPORT = "desk/clerk.py", "desk/report.py"
# Files naming a class in each way that a rename must tell apart: by another name, another class called by its name,
# imported and never used, used where no class is, and reached through its module; then a script's.
_ALIASED, _OTHER, _UNUSED, _LOOSE, _THROUGH, _SCRIPT = "desk/aliased.py", "desk/other.py", "desk/unused.py", "desk/loose.py", "desk/through.py", "till/shop.ts"
# A class calling two objects' operations of one name on one line, beside a comment, a string, a keyword and a function
# of that name.
_PAIR = "desk/pair.py"
# A spec driving the class and another of an operation of its name, with a helper, a setup, a cleanup, and a context
# beside its own that keeps another object under the same name; and code giving a dataclass's field its value by name.
_SPEC, _PRICED = "desk/clerk_spec.py", "desk/priced.py"
_LINE = "desk/line"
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
    _SPEC: '''from mamba import after, before, context, description, it
from expects import equal, expect

from desk.desk import Line
from desk.pair import Tape
from shop.ledger import Ledger


def opened() -> Ledger:
    ledger = Ledger([])
    ledger.record("first")
    return ledger


with description("a clerk's ledger"):
    with before.each:
        self.tape = Tape()
        self.kept = Ledger([])
        self.kept.record("a")  # self.kept.record

    with after.each:
        self.kept.reopen()

    with context("beside a tape"):
        with before.each:
            self.kept = Tape()

        with it("should tape an entry"):
            expect(self.kept.record("a")).to(equal("a"))

    with context("with an entry"):
        with it("should keep it"):
            expect(self.tape.record("a") or self.kept.record(
                "b")).to(equal("a"))

        with it("should open with a line's price"):
            self.line = Line(price=3)
            expect(opened().total).to(equal(self.line.price))
''',
    _PRICED: '''from dataclasses import dataclass, replace
from functools import partial

from desk.desk import Line


@dataclass
class Marked(Line):
    label: str = ""

    @classmethod
    def free(cls) -> "Marked":
        return cls(price=0)


@dataclass
class Coin:
    price: int = 0


def priced(price: int, line: Line, coin: Coin) -> list:
    made = partial(Line, price=price)
    return [Line(price=price), Marked(label="a", price=1), replace(line, price=2), replace(coin, price=3), Coin(price=4), made(price=5)]


def is_free(line: Line) -> bool:
    match line:
        case Line(price=0):
            return True
    return False


FIRST = Line(price=6)
PRICES = [FIRST.price, replace(FIRST, price=7)]
''',
}

# An operation another file's class calls, a field another file's function and its own class read, then the class itself.
RENAMES = (
    Fact("an operation a spec calls in a setup, an observation and a helper", _LEDGER, "rename_member", {"member": f"{_LEDGER}/record", "name": "enter"},
         {_SPEC: _FILES[_SPEC].replace('ledger.record("first")', 'ledger.enter("first")').replace('self.kept.record("a")  #', 'self.kept.enter("a")  #').replace("self.kept.record(\n", "self.kept.enter(\n")}),
    Fact("an operation only a spec's cleanup calls", _LEDGER, "rename_member", {"member": f"{_LEDGER}/reopen", "name": "again"}, {_SPEC: "        self.kept.again()\n"}),
    Fact("a dataclass's field given its value by name", _LINE, "rename_member", {"member": f"{_LINE}/price", "name": "cost"},
         {_SPEC: "self.line = Line(cost=3)\n            expect(opened().total).to(equal(self.line.cost))",
          _PRICED: _FILES[_PRICED].replace("cls(price=0)", "cls(cost=0)").replace("partial(Line, price=price)", "partial(Line, cost=price)")
          .replace("Line(price=price)", "Line(cost=price)").replace('label="a", price=1', 'label="a", cost=1').replace("replace(line, price=2)", "replace(line, cost=2)").replace("made(price=5)", "made(cost=5)")
          .replace("case Line(price=0)", "case Line(cost=0)").replace("FIRST = Line(price=6)", "FIRST = Line(cost=6)").replace("FIRST.price, replace(FIRST, price=7)", "FIRST.cost, replace(FIRST, cost=7)")}),
    Fact("the operation renamed back", _LEDGER, "rename_member", {"member": f"{_LEDGER}/enter", "name": "record"}, {_SPEC: 'self.kept.record("a")  #'}),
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
          _SPEC: _FILES[_SPEC].replace("import Ledger", "import Book").replace("-> Ledger:", "-> Book:").replace("Ledger([])", "Book([])")
          .replace("Line(price", "Line(cost").replace("line.price", "line.cost").replace("reopen", "again").replace('ledger.record("first")', 'ledger.keep("first")')
          .replace('self.kept.record("a")  #', 'self.kept.keep("a")  #').replace("self.kept.record(\n", "self.kept.keep(\n"),
          _LOOSE: 'from desk.unused import Book\n\n\ndef opened(old: "Book | None") -> Book:\n    """A Ledger."""\n    return old or Book([])  # a new Ledger\n'},
         {_CLERK: "Ledger", _REPORT: "Ledger"}),
    Fact("a class a script imports", _TILL, "rename", {"name": "Register"},
         {_SCRIPT: "import { Drawer, Register } from './till';\n\n// A Till.\nexport function opened(owner: string): Register {\n  return new Register(owner || 'Till');\n}\n"}),
)


with description("a class or a member renamed where other files name it"):
    with context("each renamed by its tool, named by the class's card"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": SHOP_CARD, "till": TILL_CARD, "desk": DESK_CARD}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each file gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("each renamed by its tool, named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": LEDGER, "till": TILL, "desk": DESK}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each file gives"):
            expect(self.edited.held).to(equal(self.edited.read_afresh))

    with context("that the code cannot be followed to"):
        with before.all:
            broken = {_REPORT: f"{_FILES[_REPORT]}def opened(:\n"}
            self.refused = [refusal_of("rename", _LEDGER, file, _FILES, broken, name="Book") for file in (SHOP_CARD, LEDGER)]

        with it("should be refused by name, with every file as it was"):
            expect(self.refused).to(equal([("UnreadableSource", True)] * 2))


_JUDGED = {
    "work/job.py": "class Job:\n    price: int = 0\n",
    "work/.context/work-model.md": "# work\n\n## Job\n\n------\n+ price: int\n\n## Wide : Job\n\n## Judge\n\n------\n+ last: Job\n+ all: list[Job]\n----\n+ isFit(job: Job, jobs: list[Job]): Job\n",
}
# The cards alone, the class renamed on its own card, which no code declares.
_CARDED = {"work/.context/work-model.md": _JUDGED["work/.context/work-model.md"].replace("(job: ", "(one: ").replace("+ price: int\n", "+ price: int\n----\n+ raise(share: int): int\n")}


with description("a class renamed that cards of classes no code declares extend, hold and take as a parameter"):
    with before.all:
        self.held, self.read = {}, {}
        for says, files, file, path in (*((file, _JUDGED, file, "work/job") for file in _JUDGED), *(("carded alone", _CARDED, file, "job") for file in _CARDED)):
            shop = ShopOnGraph(files)
            shop.edited(OoadClass, path, file, "rename", {"name": "Task"})
            self.held[says], self.read[says] = held_of(shop.practice), held_of(shop.read())
            shop.removed()

    with it("should leave the graph holding what a read of the cards gives"):
        expect(self.held).to(equal(self.read))

    with it("should hold the property and the operation of a class only a card declares under its new name"):
        expect([path for path, *_ in self.held["carded alone"] if path.startswith(("job/", "task/"))]).to(equal(["task/price", "task/raise"]))
