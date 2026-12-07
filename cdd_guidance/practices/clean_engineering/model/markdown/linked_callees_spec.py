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


# Code in three modules: the cart calls the ledger, whose card the billing model document writes with the ledger's
# identity, and the audit, which no model document describes.
_ACROSS = {
    "billing/ledger.py": "class Ledger:  # id:cl-ledgr1\n    def record(self, entry: str) -> str:\n        return entry\n",
    "billing/.context/billing-model.md": (
        "# Billing model\n\n## billing\n\n### **Ledger** <!-- id:cl-ledgr1 -->\n\n------\n+ record(entry: str): str\n"
    ),
    "audit/audit.py": "class Audit:\n    def note(self, entry: str) -> None:\n        return None\n",
    "shop/cart.py": (
        "from billing.ledger import Ledger\nfrom audit.audit import Audit\n\n\n"
        "class Cart:\n    def add(self, item: str) -> None:\n        Ledger.record(item)\n        Audit.note(item)\n"
    ),
}


with description("a model document rendered from code whose operation calls a class another model document describes"):
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.rule_fixture import RuleFixture
        from harness.guidance.practice_formats import RenderRequest, Written
        from harness.markdown.format import Format

        fixture = RuleFixture(CleanEngineering, _ACROSS)
        drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / "shop/cart.py"])
        self.text = MarkdownCleanEngineeringModel().render(drawn, Written(folder=fixture.root / "shop"))
        fidelity = CleanEngineering(fidelity="model").fidelities.current
        self.rendered = RenderRequest(Format("markdown"), "", Format("python"), folder=str(fixture.root / "shop"), fidelity=fidelity, drawn=drawn).render()

    with it("should write the call as a link to the heading of that class's card in the other document, found by the class's identity"):
        expect(self.text).to(contain("\t-> [Ledger](../billing/.context/billing-model.md#ledger).record\n"))

    with it("should write a call on a class no model document describes in the code's words"):
        expect(self.text).to(contain("\t-> Audit.note"))

    with it("should report the call it left in words, since it found no card for its class"):
        expect(self.rendered.unlinked).to(contain("Cart.add -> Audit.note"))
