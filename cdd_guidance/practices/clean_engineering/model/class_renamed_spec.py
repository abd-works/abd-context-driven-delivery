"""A class and its members renamed by ooad-class.rename and ooad-class.rename_member, made on the shared example of a
class's facts with two more files that name them: a class that imports the class and calls its members, and a function
that imports it with another class and reads their fields. Every line of another file that imports or calls what was
renamed writes the new name, and the knowledge graph holds what a read of the files then gives (card 971e99fb3a85)."""

from mamba import after, before, context, description, it
from expects import contain, equal, expect

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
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


# Files that mean something else by the new name, each with the line that says so.
_SHOP = {"shop/ledger.py": "class Ledger:\n    pages: int = 0\n", "paper/journal.py": "class Journal:\n    pages: int = 0\n"}
_TS_SHOP = {"shop/ledger.ts": "export class Ledger {\n  pages = 0;\n}\n", "paper/journal.ts": "export class Journal {\n  pages = 0;\n}\n"}
_IN_USE = {
    "another import": (_SHOP, "desk/use.py", "from paper.journal import Journal\nfrom shop.ledger import Ledger\n\nboth = Journal(), Ledger()\n", "Journal", 1),
    "a class of its own": (_SHOP, "desk/use.py", "from shop.ledger import Ledger\n\n\nclass Journal:\n    kept: Ledger\n", "Journal", 4),
    "a parameter": (_SHOP, "desk/use.py", "from shop.ledger import Ledger\n\n\ndef used(Journal: int) -> Ledger:\n    return Ledger()\n", "Journal", 4),
    "every name of another module": (_SHOP, "desk/use.py", "from shop.ledger import Ledger\nfrom paper.journal import *\n\nkept = Ledger()\n", "Journal", 2),
    "a module of its package": (_SHOP, "shop/__init__.py", '"""A shop."""\nfrom shop.ledger import Ledger\n', "ledger", 2),
    "another import of a script": (_TS_SHOP, "desk/use.ts", "import { Ledger } from '../shop/ledger';\nimport { Journal } from '../paper/journal';\n\nexport const both = [new Journal(), new Ledger()];\n", "Journal", 2),
    "a class a script names by no import": (_TS_SHOP, "desk/use.ts", "import { Ledger } from '../shop/ledger';\n\nexport const made = (one: Ledger) => new Map([[one, 1]]);\n", "Map", 3),
    "every name of two scripts passed on": (_TS_SHOP, "shop/index.ts", "export * from './ledger';\nexport * from '../paper/journal';\n", "Journal", 2),
}
# Files that mean nothing else by it.
_NOT_IN_USE = {
    "through its module": (_SHOP, "desk/use.py", "from shop import ledger\nfrom paper.journal import Journal\n\nboth = Journal(), ledger.Ledger()\n", "both = Journal(), ledger.Journal()"),
    "by a name of its own": (_SHOP, "desk/use.py", "from paper.journal import Journal\nfrom shop.ledger import Ledger as Kept\n\nboth = Journal(), Kept()\n", "from shop.ledger import Journal as Kept"),
    "beside a member, a key and words of that name": (_TS_SHOP, "desk/use.ts", "import { Ledger } from '../shop/ledger';\n\n// A Journal.\nexport const made = (one: Ledger) => ({ Journal: one, kept: 'Journal' });\n", "export const made = (one: Journal) => ({ Journal: one, kept: 'Journal' });"),
}
_PAGE = "import { Ledger } from '../shop/ledger';\n\nexport function Page() {\n  const kept = new Ledger();\n  return <p title=\"Ledger\">Each Ledger has {kept.pages}</p>;\n}\n"


def _called(files: dict[str, str], name: str) -> tuple[EditedProject, dict[str, str], str]:
    """The project of files once shop's Ledger is asked to be called name, what it held before, and what it is refused with."""
    project = EditedProject(files)
    was, declaring = project.texts, next(file for file in files if file.startswith("shop/ledger."))
    try:
        project.call("ooad-class.rename", file=declaring, read_path="shop/ledger", name=name)
    except Exception as refused:
        return project, was, str(refused)
    return project, was, ""


# Card 2e5448a073a0: a class renamed to the name of a class beside it in its module, the two then at one path.
with description("a class renamed to the name of another class of its module"):
    with before.all:
        self.project, self.was, self.refused = _called({**_SHOP, "shop/journal.py": "class Journal:\n    lines: int = 0\n"}, "Journal")

    with after.all:
        projects_closed()

    with it("should be refused, naming the class already there"):
        expect(self.refused).to(contain("its parent already holds shop/journal"))

    with it("should leave every file as it was"):
        expect(self.project.texts).to(equal(self.was))


with description("a class renamed to a name a file that names it uses for something else"):
    with before.all:
        self.told = {says: _called({**shop, file: text}, name) for says, (shop, file, text, name, _line) in _IN_USE.items()}
        self.lines = {says: f"{file} line {line} means something else by {name}" for says, (_shop, file, _text, name, line) in _IN_USE.items()}

    with after.all:
        projects_closed()

    with it("should be refused, naming the file and the line"):
        expect({says: line for says, line in self.lines.items() if line not in self.told[says][2]}).to(equal({}))

    with it("should leave every file as it was"):
        expect([says for says, (project, was, _refused) in self.told.items() if project.texts != was]).to(equal([]))


with description("a class renamed to a name the files that name it use nowhere in its place"):
    with before.all:
        self.texts = {says: _called({**shop, file: text}, "Journal")[0].texts[file] for says, (shop, file, text, _line) in _NOT_IN_USE.items()}

    with after.all:
        projects_closed()

    with it("should be written in each"):
        expect({says: self.texts[says] for says, (_shop, _file, _text, line) in _NOT_IN_USE.items() if line not in self.texts[says]}).to(equal({}))


with description("a class renamed whose name a page shows"):
    with before.all:
        self.project = EditedProject({"shop/ledger.ts": _TS_SHOP["shop/ledger.ts"], "desk/Page.tsx": _PAGE})
        self.answer = self.project.call("ooad-class.rename", file="shop/ledger.ts", read_path="shop/ledger", name="Journal")

    with after.all:
        projects_closed()

    with it("should be written in the code, and the words left as a person reads them"):
        expect(self.project.texts["desk/Page.tsx"]).to(equal(_PAGE.replace("{ Ledger }", "{ Journal }").replace("new Ledger", "new Journal")))

    with it("should tell the line of those words"):
        expect([each.split(":")[0] for each in self.answer["mentions_left"]]).to(equal(["desk/Page.tsx line 5"]))


# A class that overrides the member, carded with the colon straight after its name.
_BRANCH = {
    "shop/ledger.py": "class Ledger:\n    def total(self) -> int:\n        return 1\n",
    "desk/branch.py": "from shop.ledger import Ledger\n\n\nclass Branch(Ledger):\n    def total(self) -> int:\n        return 2\n",
    "desk/.context/desk-model.md": "# desk\n\n## Branch: Ledger\n\nKeeps its own.\n\n------\n+ name: str\n----\n+ total(): int\n",
}


with description("a member renamed that a class overrides whose card writes its colon straight after its name"):
    with before.all:
        self.project = EditedProject(_BRANCH)
        self.project.call("ooad-class.rename_member", file="shop/ledger.py", read_path="shop/ledger", member="shop/ledger/total", name="balance")

    with after.all:
        projects_closed()

    with it("should be written on that card too"):
        expect(self.project.texts["desk/.context/desk-model.md"]).to(equal(_BRANCH["desk/.context/desk-model.md"].replace("total", "balance")))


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

    with it("should hold the property, the operation and its parameter of a class only a card declares under its new name"):
        expect([path for path, *_ in self.held["carded alone"] if path.startswith(("job/", "task/"))]).to(equal(["task/price", "task/raise", "task/raise/share"]))
