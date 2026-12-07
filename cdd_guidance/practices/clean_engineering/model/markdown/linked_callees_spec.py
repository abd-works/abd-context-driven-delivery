"""The calls a model document writes under an operation rendered from code: a call on a class the document holds is a
link to that class's heading, which is how the graph knows which class the call means."""

from expects import contain, expect, equal
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel

_CODE = (
    "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n\n\n"
    "class Cart:\n    def add(self, item: str) -> None:\n        Ledger.record(item)\n        Audit.note(item)\n"
)


with description("a model document rendered from code whose operation calls classes"):
    with before.all:
        self.text = MarkdownCleanEngineeringModel().render(PythonCleanEngineeringModel().parse(_CODE, "shop/cart.py"))
        self.read = MarkdownCleanEngineeringModel().parse(self.text)

    with it("should write a call on a class the document holds as a link to that class's heading"):
        expect(self.text).to(contain("\t-> [Ledger](#ledger).record\n"))

    with it("should write a call on a class the document does not hold in the code's words, since it knows no heading for it"):
        expect(self.text).to(contain("\t-> Audit.note"))

    with it("should read the link back as the call the card writes"):
        cart = next(oclass for oclass in self.read.every_class() if oclass.name == "Cart")
        expect(cart.operations[-1].callees).to(equal(["[Ledger](#ledger).record", "Audit.note"]))
