"""A class model document's headings hold names only: a class is named by its heading, a renamed class or module is
written under its new name, and a class added is written with no identity mark, since a class's path is its module and
its name."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass

_DOCUMENT = (
    "# shop/ledger\n"
    "\n"
    "- **Purpose:** keep the shop's ledger.\n"
    "\n"
    "## Ledger\n"
    "\n"
    "+ Ledger(owner: str)\n"
    "------\n"
    "+ balance: int\n"
    "----\n"
    "+ record(entry: str): str\n"
)


def _ledger(model):
    return model.modules[0].classes[0]


with description("a class model document whose headings hold names only"):
    with before.all:
        self.model = MarkdownCleanEngineeringModel().parse(_DOCUMENT)

    with context("that is read"):
        with it("should name the class by its heading"):
            expect(_ledger(self.model).name).to(equal("Ledger"))

        with it("should name the module by its heading"):
            expect(self.model.modules[0].name).to(equal("shop/ledger"))

    with context("whose class is renamed"):
        with before.all:
            renamed = MarkdownCleanEngineeringModel().parse(_DOCUMENT)
            _ledger(renamed).name = "Book"
            self.written = MarkdownCleanEngineeringModel().render(renamed)

        with it("should write the class under its new name"):
            expect(self.written).to(contain("## Book\n"))

    with context("whose module is renamed"):
        with before.all:
            renamed = MarkdownCleanEngineeringModel().parse(_DOCUMENT)
            renamed.modules[0].name = "shop/books"
            self.written = MarkdownCleanEngineeringModel().render(renamed)

        with it("should write the module under its new name"):
            expect(self.written).to(contain("# shop/books\n"))

    with context("with a class added to its module"):
        with before.all:
            grown = MarkdownCleanEngineeringModel().parse(_DOCUMENT)
            grown.modules[0].classes.append(MarkdownOoadClass("Journal", 2))
            self.written = MarkdownCleanEngineeringModel().render(grown)

        with it("should write the added class under its name"):
            expect(MarkdownCleanEngineeringModel().parse(self.written).modules[0].classes[1].name).to(equal("Journal"))

        with it("should write no identity mark"):
            expect(self.written).not_to(contain("<!-- id:"))

with description("a class card headed with the file it is written in, in brackets"):
    with before.all:
        model = MarkdownCleanEngineeringModel().parse(
            "# shop/ledger\n\n## Ledger (ledger.py)\n\n+ Ledger(owner: str)\n------\n+ balance: int\n")
        self.card = _ledger(model)

    with it("should read the class by its name alone, as its code declares it"):
        expect(self.card.name).to(equal("Ledger"))

    with it("should write the file again in the heading of a card that changed"):
        self.card.intent = "What the shop is owed."
        expect(self.card.render()).to(contain("## Ledger (ledger.py)\n\nWhat the shop is owed.\n"))

    with it("should read the signature named after the class as its constructor"):
        expect(self.card.members_above_divider).to(equal([]))
