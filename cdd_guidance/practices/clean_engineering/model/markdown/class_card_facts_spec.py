"""Mamba spec for what a class card's class saves with the graph: the class's language as its ``description``, and
each concept its members serve (the `// Lines` section each sits in) as a concept of the class grouping them, so a view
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

    with it("should hold each concept as a concept of the class, grouping the members of its section"):
        expect([(concept.name, [member.name for member in concept.members]) for concept in self.cart.concepts]).to(
            equal([("Cart", ["cartId"]), ("Lines", ["lines", "add"])]))

    with it("should save no concept among a member's facts"):
        expect("concept" in _member(self.cart, "add").facts).to(equal(False))


STATIC_CARD = """# order

## OrderTicket

------
// Creation
+ {static} create(order: Order): OrderTicket
+ ticketId: str
"""


with description("a class card whose operation is marked {static}") as self:
    with before.each:
        self.ticket = MarkdownCleanEngineeringModel().parse(STATIC_CARD).modules[0].classes[0]

    with it("should read the operation, marked static"):
        expect([(operation.name, operation.is_static) for operation in self.ticket.operations]).to(equal([("create", True)]))

    with it("should group the static operation under the concept its section names"):
        expect([(concept.name, [member.name for member in concept.members]) for concept in self.ticket.concepts]).to(
            equal([("Creation", ["create", "ticketId"])]))


# A card written before concepts existed: its notes stand at the start of the line, directly under the member they note,
# and a ---- divides its properties from its operations, as a card of concept sections never does.
NOTES_CARD = """# billing

### **Payment** <<Entity>>

- **Authorising.** The Payment authorises itself.

+ Payment(amount: int)
------
+ amount: int
// in cents
+ authorised: bool
----
+ authorise(): bool
// an amount of zero is refused
+ refund(): None
"""


with description("a class card whose notes stand at the start of the line, directly under their members") as self:
    with before.each:
        self.payment = MarkdownCleanEngineeringModel().parse(NOTES_CARD).modules[0].classes[0]

    with it("should hold no concept"):
        expect(self.payment.concepts).to(equal([]))

    with it("should keep each note on the property above it"):
        expect(_member(self.payment, "amount").notes()).to(equal(["in cents"]))

    with it("should keep each note on the operation above it"):
        expect(_member(self.payment, "authorise").invariant_lines()).to(equal(["an amount of zero is refused"]))
