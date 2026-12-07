"""A class model document whose class headings carry identity marks: a class carries the identity its heading names,
is named without the mark, and a renamed class is written with its identity, so the class its document describes and
the class its code or drawing writes are known as one."""

from expects import contain, equal, expect, match
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass
from harness.markdown.identity_mark import IDENTITY_SHAPE

_DOCUMENT = (
    "# shop/ledger\n"
    "\n"
    "- **Purpose:** keep the shop's ledger.\n"
    "\n"
    "## Ledger <!-- id:cl-4k2p9x -->\n"
    "\n"
    "+ Ledger(owner: str)\n"
    "------\n"
    "+ balance: int\n"
    "----\n"
    "+ record(entry: str): str\n"
)


def _ledger(model):
    return model.modules[0].classes[0]


with description("a class model document whose class headings carry identity marks"):
    with before.all:
        self.model = MarkdownCleanEngineeringModel().parse(_DOCUMENT)

    with context("that is read"):
        with it("should give the class the identity its heading names"):
            expect(_ledger(self.model).identity).to(equal("cl-4k2p9x"))

        with it("should name the class without the mark"):
            expect(_ledger(self.model).name).to(equal("Ledger"))

    with context("whose marked class is renamed"):
        with before.all:
            renamed = MarkdownCleanEngineeringModel().parse(_DOCUMENT)
            _ledger(renamed).name = "Book"
            self.written = MarkdownCleanEngineeringModel().render(renamed)

        with it("should write the new name with the class's identity"):
            expect(self.written).to(contain("## Book <!-- id:cl-4k2p9x -->\n"))

    with context("with a class added to its module"):
        with before.all:
            grown = MarkdownCleanEngineeringModel().parse(_DOCUMENT)
            grown.modules[0].classes.append(MarkdownOoadClass("Journal", 2))
            self.written = MarkdownCleanEngineeringModel().render(grown)
            self.journal = MarkdownCleanEngineeringModel().parse(self.written).modules[0].classes[1]

        with it("should write the added class with an identity minted for it"):
            expect(self.journal.identity).to(match(IDENTITY_SHAPE))

        with it("should keep the identity of the class it read"):
            expect(self.written).to(contain("## Ledger <!-- id:cl-4k2p9x -->\n"))


_UNMARKED = _DOCUMENT.replace(" <!-- id:cl-4k2p9x -->", "")


with description("a class model document whose class headings carry no identity marks"):
    with context("that is written back with a class added"):
        with before.all:
            grown = MarkdownCleanEngineeringModel().parse(_UNMARKED)
            grown.modules[0].classes.append(MarkdownOoadClass("Journal", 2))
            self.written = MarkdownCleanEngineeringModel().render(grown)

        with it("should write the added class without an identity"):
            expect(self.written).not_to(contain("<!-- id:"))

    with context("whose identities are minted once"):
        with before.all:
            self.minted = MarkdownCleanEngineeringModel().parse(_UNMARKED)
            self.minted.mint_identities()
            self.written = MarkdownCleanEngineeringModel().render(self.minted)

        with it("should write the class with the identity minted for it"):
            expect(_ledger(MarkdownCleanEngineeringModel().parse(self.written)).identity).to(equal(_ledger(self.minted).identity))

        with it("should write the module with the identity minted for it"):
            expect(MarkdownCleanEngineeringModel().parse(self.written).modules[0].identity).to(equal(self.minted.modules[0].identity))


_MARKED_MODULE = _DOCUMENT.replace("# shop/ledger\n", "# shop/ledger <!-- id:mo-7l3dgr -->\n")


with description("a class model document whose module heading carries an identity mark"):
    with before.all:
        self.model = MarkdownCleanEngineeringModel().parse(_MARKED_MODULE)

    with context("that is read"):
        with it("should give the module the identity its heading names"):
            expect(self.model.modules[0].identity).to(equal("mo-7l3dgr"))

        with it("should name the module without the mark"):
            expect(self.model.modules[0].name).to(equal("shop/ledger"))

    with context("that is written back unchanged"):
        with it("should write the module heading with its mark"):
            expect(MarkdownCleanEngineeringModel().render(self.model)).to(contain("# shop/ledger <!-- id:mo-7l3dgr -->\n"))

    with context("whose module is renamed"):
        with before.all:
            renamed = MarkdownCleanEngineeringModel().parse(_MARKED_MODULE)
            renamed.modules[0].name = "shop/books"
            self.written = MarkdownCleanEngineeringModel().render(renamed)

        with it("should write the new name with the module's identity"):
            expect(self.written).to(contain("# shop/books <!-- id:mo-7l3dgr -->\n"))
