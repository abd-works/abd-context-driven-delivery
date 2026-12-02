"""Mamba spec for the facts a class card's class and members save with the graph: the class's language as its
``description``, and the concept each member serves (the `// Lines` section it sits in) as its ``concept``, so a view
that shows the card, such as the story explorer's class box, reads them from the graph rather than from the file."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel

LANGUAGE = "A cart holds the lines a Customer picks."

CARD = f"""# cart

## Cart

{LANGUAGE}

------
// Cart
+ cartId: CartId
// Lines
+ << composition >> lines: Line[]
+ add(line: Line): Line
"""


def _member(cart, name: str):
    return next(member for member in [*cart.properties, *cart.operations] if member.name == name)


with description("a class card read from a class model") as self:
    with before.each:
        self.cart = MarkdownCleanEngineeringModel().parse(CARD).modules[0].classes[0]

    with it("should save the class's language as its description"):
        expect(self.cart.facts["description"]).to(equal(LANGUAGE))

    with it("should save the concept a property serves"):
        expect(_member(self.cart, "lines").facts["concept"]).to(equal("Lines"))

    with it("should save the concept an operation serves"):
        expect(_member(self.cart, "add").facts["concept"]).to(equal("Lines"))
