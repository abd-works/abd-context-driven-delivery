"""A class model document whose class headings carry identity marks: a class carries the identity its heading names,
is named without the mark, and a renamed class is written with its identity, so the class its document describes and
the class its code or drawing writes are known as one."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel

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
