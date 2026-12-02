"""Mamba spec for a class card that opens with its language.

At model fidelity each class's language sits on its own card, under its heading and above its members: a short story
told from the class (what it is for, how it works, which classes it works with, the states it moves through), then one
``-`` bullet per responsibility. The reader keeps all of it as the class's intent, paragraph breaks included, and still
reads the constructor and members below it; a card written again from the class writes the language back as it was.
"""

from mamba import description, context, it, before
from expects import equal, contain, expect

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import ClassCard
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import (
    MarkdownCleanEngineeringModel,
)

STORY = (
    "The *Cart* is the customer's order while they are still building it. The Cart turns each plan the customer picks "
    "into a *Line*, and becomes the customer's once they verify an account."
)
SECOND_PARAGRAPH = "When the order is placed, the Cart closes, and nothing in it changes."
LINES_BULLET = (
    "- **Lines.** The Cart adds a Line for each plan the customer picks. When the customer removes a line, the Cart tells "
    "the *Line* it has left the order, and the Line gives up what it was holding."
)
PRICE_BULLET = (
    "- **Price.** The Cart calculates the monthly charge from its Lines' plan prices less its *FamilyDiscount*; the "
    "*ProductOrder* takes the first bill as its up-front payment."
)
LANGUAGE = "\n\n".join([STORY, SECOND_PARAGRAPH, f"{LINES_BULLET}\n{PRICE_BULLET}"])

CARD = f"""# cart

- **Purpose:** hold the customer's order while they build it.

## **Cart**

{LANGUAGE}

+ Cart(id: string)
\t// handed out by CartRepository.create
------
+ << composition >> lines: Line[]
\t// at most 5
----
+ addLine(plan: Plan): Line
- _renumber(): None
"""


with description("a class card that opens with its language") as self:
    with before.each:
        self.model = MarkdownCleanEngineeringModel().parse(CARD)
        self.cart = self.model.modules[0].classes[0]

    with context("its intent"):
        with it("should keep the story and one bullet per responsibility, with their paragraph breaks"):
            expect(self.cart.intent).to(equal(LANGUAGE))

    with context("its typed block"):
        with it("should read the constructor below the language, not a responsibility bullet"):
            constructors = [op.name for op in self.cart.operations if op.name == "Cart"]
            expect(constructors).to(equal(["Cart"]))

        with it("should read the properties and operations below the language"):
            expect(([prop.name for prop in self.cart.properties], [op.name for op in self.cart.operations if op.name != "Cart"])).to(
                equal((["lines"], ["addLine", "_renumber"])))

    with context("that is written again after a member changes"):
        with before.each:
            self.cart.operations[-1].name = "_number"
            self.written = self.model.render(self.model)

        with it("should write the language under the heading, above the members, as it was read"):
            expect(self.written).to(contain(f"Cart\n\n{LANGUAGE}\n\n+ Cart("))


# A card whose members are gathered into one section for each concept they serve: a comment naming the concept, written at
# the start of a line, then that concept's properties and its operations, with no ---- between them.
CONCEPT_CARD = """# cart

## **Cart**

------
// Lines
+ << composition >> lines: Line[]
	// at most 5
+ addLine(plan: Plan): Line
	// stores
// Price
+ monthlyCharge: number
// Voucher
+ applyVoucher(voucher: AppliedVoucher): void
"""


with description("a class card whose members sit in one section for each concept") as self:
    with before.each:
        self.model = MarkdownCleanEngineeringModel().parse(CONCEPT_CARD)
        self.cart = self.model.modules[0].classes[0]

    with it("should read each section's properties as properties and its operations as operations"):
        expect(([prop.name for prop in self.cart.properties], [op.name for op in self.cart.operations])).to(
            equal((["lines", "monthlyCharge"], ["addLine", "applyVoucher"])))

    with it("should give each member the concept of the section it sits in"):
        expect([member.concept.name for member in [*self.cart.properties, *self.cart.operations]]).to(equal(["Lines", "Price", "Lines", "Voucher"]))

    with it("should not take a concept comment as a note on the property above it"):
        expect(self.cart.properties[0].notes()).to(equal(["at most 5"]))

    with it("should not take a concept comment as an invariant of the operation above it"):
        expect([invariant.text for invariant in self.cart.operations[0].invariants]).to(equal(["stores"]))

    with it("should write each concept's section once, its properties then its operations, a blank line before every concept"):
        expect("\n".join(ClassCard([]).lines_of(self.cart))).to(contain(
            "------\n\n// Lines\n+ << composition >> lines: Line[]\n\t// at most 5\n+ addLine(plan: Plan): Line\n\t// stores\n"
            "\n// Price\n+ monthlyCharge: number\n\n// Voucher\n+ applyVoucher(voucher: AppliedVoucher): void"))


# A card whose members all serve one concept, named by a heading that adds nothing.
ONE_CONCEPT_CARD = """# cart

## **Cart**

------
// Cart
+ monthlyCharge: number
+ applyVoucher(voucher: AppliedVoucher): void
"""


with description("a class card whose members all serve one concept") as self:
    with before.each:
        self.cart = MarkdownCleanEngineeringModel().parse(ONE_CONCEPT_CARD).modules[0].classes[0]
        self.written = "\n".join(ClassCard([]).lines_of(self.cart))

    with it("should write no concept heading, since one heading tells a reader nothing"):
        expect(self.written).not_to(contain("// Cart"))

    with it("should part its properties from its operations as a card with no concepts does"):
        expect(self.written).to(contain("------\n+ monthlyCharge: number\n----\n+ applyVoucher(voucher: AppliedVoucher): void"))

    with it("should still hold its one concept, grouping every member, as the card writes it"):
        expect([(concept.name, len(concept.members)) for concept in self.cart.concepts]).to(equal([("Cart", 2)]))


# A card whose heading names a concept no member serves, written directly above the next heading.
EMPTY_CONCEPT_CARD = """# cart

## **Cart**

------
// Lines
+ addLine(plan: Plan): Line
// Voucher
// Price
+ monthlyCharge: number
"""


with description("a class card with a concept heading no member sits under") as self:
    with before.each:
        self.cart = MarkdownCleanEngineeringModel().parse(EMPTY_CONCEPT_CARD).modules[0].classes[0]

    with it("should hold the heading as a concept that groups no member, in the order the card writes it"):
        expect([(concept.name, len(concept.members)) for concept in self.cart.concepts]).to(
            equal([("Lines", 1), ("Voucher", 0), ("Price", 1)]))
