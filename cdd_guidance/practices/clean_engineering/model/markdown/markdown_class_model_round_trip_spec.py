"""Mamba spec for `a domain model Markdown document` rendered back to Markdown.

The fixture is a trimmed copy of a pml-web domain model: a document title over bounded-context
modules, aggregate headings inside each module, and bold class cards under each aggregate.
"""

from pathlib import Path

from mamba import description, context, it, before
from expects import equal, contain, be_true, expect

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import (
    MarkdownCleanEngineeringModel,
)

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "domain-model.md"


def _content(model):
    """Module and class names with each class's intent, properties, and operations."""
    return [
        (
            module.name,
            [
                (
                    loaded.name,
                    loaded.intent,
                    [prop.save() for prop in loaded.properties],
                    [operation.save() for operation in loaded.operations],
                )
                for loaded in module.classes
            ],
        )
        for module in model.modules
    ]


with description("a domain model Markdown document") as self:
    with before.each:
        self.text = FIXTURE.read_text(encoding="utf-8")
        self.parsed = MarkdownCleanEngineeringModel().parse(self.text)
        self.rendered = MarkdownCleanEngineeringModel().render(self.parsed)

    with context("parsed"):
        with it("should hold one module per bounded context that has class cards"):
            expect([module.name for module in self.parsed.modules]).to(
                equal(["Customer | custom", "Inventory | custom"])
            )

        with it("should hold one class per class card"):
            expect([[c.name for c in module.classes] for module in self.parsed.modules]).to(equal([
                ["AccountCredentials", "CredentialsValidation", "PasswordReset", "CredentialsRepository"],
                ["Plan", "PlanFeature", "PlanRepository", "PaymentGateway"],
            ]))

        with it("should read each card's properties and operations"):
            card = self.parsed.modules[0].classes[0]
            expect([prop.name for prop in card.properties]).to(contain("email", "validation", "passwordReset"))
            expect([operation.name for operation in card.operations]).to(contain("register", "signOut"))

    with context("rendered back to Markdown"):
        with it("should write the document it was parsed from"):
            expect(self.rendered).to(equal(self.text))

        with it("should parse to the same modules, classes, properties, and operations"):
            again = MarkdownCleanEngineeringModel().parse(self.rendered)
            expect(_content(again)).to(equal(_content(self.parsed)))

    with context("with a new operation on one class"):
        with before.each:
            card = self.parsed.modules[1].classes[2]
            from cdd_guidance.practices.clean_engineering.model.operation import Operation
            card.operations.append(Operation.from_signature("retire(plan: Plan): void"))
            self.rendered = MarkdownCleanEngineeringModel().render(self.parsed)

        with it("should write that card from the model under its own heading"):
            expect(self.rendered).to(contain("#### **PlanRepository** <<Repository>>\n"))
            expect(self.rendered).to(contain("+ retire(plan: Plan): void"))

        with it("should leave every other card as written"):
            others = self.text.split("#### **PlanRepository**")[0]
            expect(self.rendered.startswith(others)).to(be_true)

    with context("with a module renamed and a module the document did not have"):
        with before.each:
            from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownModule

            self.parsed.modules[0].name = "Customers"
            added = MarkdownModule("Billing", 3)
            added.description = "Charges the plans."
            self.parsed.modules.append(added)
            self.rendered = self.parsed.render(self.parsed)

        with it("should write the renamed module's heading in its own place"):
            expect(self.rendered).to(contain("## Customers\n"))

        with it("should write the new module after the document, with its own heading and description"):
            expect(self.rendered.endswith("## Billing\n\nCharges the plans.\n\n")).to(be_true)

    with context("rendered through the clean engineering render tool"):
        with it("should write the document it was given"):
            result = CleanEngineering(fidelity="model").render("markdown", self.text, source="markdown")
            expect(result.content).to(equal(self.text))


_CART_CARD = """# orders

## Cart

------
+ total: Money
	// never below zero
----
+ checkout(): Order

**Invariants**

- A cart belongs to one customer.
"""


with description("a class card whose class lists invariants no single member governs") as self:
    with before.all:
        self.read = MarkdownCleanEngineeringModel().parse(_CART_CARD)
        self.cart = self.read.modules[0].classes[0]

    with it("should read the invariants its Invariants list names onto the class"):
        expect(self.cart.invariants).to(equal(["A cart belongs to one customer."]))

    with it("should read no operation out of the Invariants list"):
        expect([operation.name for operation in self.cart.operations]).to(equal(["checkout"]))

    with it("should write the Invariants list back under the class's members when the class changed"):
        self.cart.invariants.append("A cart holds one line per plan.")
        written = MarkdownCleanEngineeringModel().render(self.read)
        expect(written).to(contain("**Invariants**\n\n- A cart belongs to one customer.\n- A cart holds one line per plan."))


_UNDIVIDED_CARDS = """# Change Log Persistence Model

## ChangeLog

The session's record of every edit.

+ append(change: NodeChange): NodeChange
- _write(change: NodeChange): None

## NodeChange <<Value Object>>

One edit to the model.

+ position: int

## Comments

+ Comments(session: Session)
	// made for one session
+ load(session: str): Comments
	// the comments of that session
------
+ session_file: str
"""


with description("a class card whose members stand above a missing `------`") as self:
    with before.all:
        classes = MarkdownCleanEngineeringModel().parse(_UNDIVIDED_CARDS).modules[0].classes
        self.change_log, self.node_change, self.comments = classes

    with it("should read no constructor out of an operation not named after the class"):
        expect([operation.name for operation in self.change_log.operations]).to(equal([]))

    with it("should keep the operations written above the card's divider, to report them"):
        expect(self.change_log.members_above_divider).to(equal([
            "+ append(change: NodeChange): NodeChange", "- _write(change: NodeChange): None"]))

    with it("should keep the class's intent free of the member lines"):
        expect(self.change_log.intent).to(equal("The session's record of every edit."))

    with it("should read no property out of a property written above the card's divider"):
        expect(self.node_change.properties).to(equal([]))

    with it("should keep the property written above the card's divider, to report it"):
        expect(self.node_change.members_above_divider).to(equal(["+ position: int"]))

    with it("should read the constructor named after the class, with the notes under it"):
        expect([(operation.name, operation.invariant_lines()) for operation in self.comments.operations]).to(
            equal([("Comments", ["made for one session"])]))

    with it("should keep a factory written beside the constructor, to report it"):
        expect(self.comments.members_above_divider).to(equal(["+ load(session: str): Comments"]))
