"""A class and its members renamed by ooad-class.rename and ooad-class.rename_member, made on the shared example of a
class's facts with two more files that name them: a class that imports the class and calls its members, and a function
that imports it with another class and reads their fields. Every line of another file that imports or calls what was
renamed writes the new name, and the knowledge graph holds what a read of the files then gives (card 971e99fb3a85)."""

from mamba import description, context, it, before
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import FILES, LEDGER, SHOP_CARD, Fact, FactsEdited

_LEDGER, _JOURNAL = "shop/ledger", "shop/journal"
_CLERK, _REPORT = "desk/clerk.py", "desk/report.py"
_FILES = {
    **FILES,
    _CLERK: "from shop.ledger import Ledger\n\n\nclass Clerk:\n    def __init__(self, ledger: Ledger) -> None:\n        self.ledger = ledger\n\n"
            "    def sell(self, entry: str) -> str:\n        return self.ledger.record(entry)\n\n    def count(self) -> int:\n        return Ledger.empty().total\n",
    _REPORT: "from shop.ledger import Journal, Ledger\n\n\ndef pages_of(journal: Journal, ledger: Ledger) -> int:\n    return journal.pages + len(ledger.entries)\n",
}

# An operation another file's class calls, a field another file's function and its own class read, then the class itself.
RENAMES = (
    Fact("an operation another file calls", _LEDGER, "rename_member", {"member": f"{_LEDGER}/record", "name": "keep"},
         {_CLERK: "return self.ledger.keep(entry)", SHOP_CARD: "+ keep(entry: str): str"},
         {_CLERK: ".record("}),
    Fact("a field another file and its own class read", _JOURNAL, "rename_member", {"member": f"{_JOURNAL}/pages", "name": "leaves"},
         {_REPORT: "return journal.leaves + len(", LEDGER: "self.leaves += 1", SHOP_CARD: "+ leaves: int"},
         {_REPORT: "journal.pages", LEDGER: "self.pages"}),
    Fact("a class other files import", _LEDGER, "rename", {"name": "Book"},
         {_CLERK: "from shop.ledger import Book\n", _REPORT: "from shop.ledger import Journal, Book\n", SHOP_CARD: "## Book"},
         {_CLERK: "Ledger", _REPORT: "Ledger"}),
)


def _of_other_files(held: list[tuple]) -> list[tuple]:
    """What the graph holds of each node read from a file other than the one declaring the renamed classes, which the
    graph takes the rename of itself."""
    return [each for each in held if each[2] != LEDGER]


with description("a class or a member renamed where other files name it"):
    with context("each renamed by its tool, named by the class's card"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": SHOP_CARD}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each other file gives"):
            expect(_of_other_files(self.edited.held)).to(equal(_of_other_files(self.edited.read_afresh)))

    with context("each renamed by its tool, named by the code that declares the class"):
        with before.all:
            self.edited = FactsEdited(RENAMES, {"shop": LEDGER}, _FILES)

        with it("should write the new name on each line of another file that imports it or calls it"):
            expect(self.edited.unwritten).to(equal({}))

        with it("should leave the graph holding what a read of each other file gives"):
            expect(_of_other_files(self.edited.held)).to(equal(_of_other_files(self.edited.read_afresh)))
