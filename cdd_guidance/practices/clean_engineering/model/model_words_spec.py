"""A class model rendered over the document it replaces, from a format that writes no prose: each module and class takes
the words the document held for it, found by its place under the same parent, never by its name."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel

_DOCUMENT = (
    "# shop/ledger\n"
    "\n"
    "- **Purpose:** keep the shop's ledger.\n"
    "\n"
    "## Constraint\n"
    "\n"
    "Records only what the till takes.\n"
    "\n"
    "## Ledger\n"
    "\n"
    "Keeps every entry the shop records.\n"
    "\n"
    "+ record(entry: str): str\n"
    "\n"
    "## Till\n"
    "\n"
    "Holds the cash the shop takes.\n"
    "\n"
    "+ open(): None\n"
)


def _drawn(document: str) -> MarkdownCleanEngineeringModel:
    """The model document as a drawing writes it: the same modules and classes, with no prose."""
    model = MarkdownCleanEngineeringModel().parse(document)
    for module in model.modules:
        module.constraint = ""
        for oclass in module.classes:
            oclass.intent = ""
    return model


with description("a class model given the words of the document it is written over"):
    with context("whose class is renamed at its place"):
        with before.all:
            self.model = _drawn(_DOCUMENT)
            self.model.modules[0].classes[0].name = "Journal"
            self.model.take_words_from(MarkdownCleanEngineeringModel().parse(_DOCUMENT))

        with it("should give the renamed class the intent the document held for it"):
            expect(self.model.modules[0].classes[0].intent).to(equal("Keeps every entry the shop records."))

    with context("whose classes are written in the document's order"):
        with before.all:
            self.model = _drawn(_DOCUMENT)
            self.model.modules[0].classes[1].name = "Drawer"
            self.model.take_words_from(MarkdownCleanEngineeringModel().parse(_DOCUMENT))

        with it("should give each class the words of the document's class at its place"):
            expect([oclass.intent for oclass in self.model.modules[0].classes]).to(equal(["Keeps every entry the shop records.", "Holds the cash the shop takes."]))

    with context("whose module is renamed"):
        with before.all:
            self.model = _drawn(_DOCUMENT)
            self.model.modules[0].name = "shop/books"
            self.model.take_words_from(MarkdownCleanEngineeringModel().parse(_DOCUMENT))

        with it("should give the module the constraint of the document's module at its place"):
            expect(self.model.modules[0].constraint).to(equal("Records only what the till takes."))


_MEMBERS = (
    "# shop/ledger\n"
    "\n"
    "## Ledger\n"
    "\n"
    "+ Ledger(owner: str)\n"
    "------\n"
    "+ balance: int\n"
    "  // never negative\n"
    "----\n"
    "+ record(entry: str): str\n"
    "  // appends the entry\n"
    "+ close(): None\n"
    "  // seals the ledger\n"
)


def _bare(document: str) -> MarkdownCleanEngineeringModel:
    """The model document as a drawing writes it: the same members, with none of their `//` lines."""
    model = MarkdownCleanEngineeringModel().parse(document)
    for member in [*model.modules[0].classes[0].operations, *model.modules[0].classes[0].properties]:
        member.invariants = []
        member.description = ""
    return model


def _words(model: MarkdownCleanEngineeringModel) -> dict:
    ledger = model.modules[0].classes[0]
    return {member.name: member.description for member in [*ledger.operations, *ledger.properties]}


with description("a class whose members are given the words of the document it is written over"):
    with context("whose operation and property are renamed at their places"):
        with before.all:
            self.model = _bare(_MEMBERS)
            ledger = self.model.modules[0].classes[0]
            ledger.operations[1].name = "append"
            ledger.properties[0].name = "total"
            self.model.take_words_from(MarkdownCleanEngineeringModel().parse(_MEMBERS))

        with it("should give each member the words of the document's member at its place"):
            expect(_words(self.model)).to(equal({"Ledger": "", "append": "appends the entry", "close": "seals the ledger", "total": "never negative"}))
