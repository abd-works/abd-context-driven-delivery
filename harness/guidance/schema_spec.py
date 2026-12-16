"""A schema type: the fields written optional, and the relationships its nodes must have."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.guidance.schema import Schema

_ORDER = """\
order:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: customer
  lines: [line]
  payment: card | voucher
  coupon?: [coupon]
  total: money | number
  status: "open" | "paid"
"""


with description("a schema type"):
    with before.each:
        self.order = Schema(_ORDER).types["order"]

    with it("should keep the fields written optional"):
        expect(self.order.optional).to(equal({"coupon"}))

    with it("should keep an optional field among its fields"):
        expect(self.order.fields).to(contain(("coupon", "[coupon]")))

    with it("should require each field naming only other schema types"):
        expect(self.order.required_relationships).to(equal({"lines": ("line",), "payment": ("card", "voucher")}))

    with it("should relate it by every field with a value that does not describe the type itself"):
        names = [relationship.name for relationship in self.order.relationships]
        expect(names).to(equal(["id", "belongsTo", "lines", "payment", "coupon", "total", "status"]))

    with it("should name the types a relationship's value names, value types left out"):
        total = next(relationship for relationship in self.order.relationships if relationship.name == "total")
        expect(total.targets).to(equal(("money",)))

    with it("should name no type for a quoted value"):
        status = next(relationship for relationship in self.order.relationships if relationship.name == "status")
        expect(status.targets).to(equal(()))

    with it("should say the values a fact written as quoted words can have, and none for any other"):
        choices = {relationship.name: relationship.choices for relationship in self.order.relationships if relationship.choices}
        expect(choices).to(equal({"status": ("open", "paid")}))

    with it("should not require the back-edge of a child list, though it names a type"):
        belongs = next(relationship for relationship in self.order.relationships if relationship.name == "belongsTo")
        expect((belongs.references, belongs.is_required)).to(equal((("customer",), False)))

    with it("should lead to one node by a relationship written alone, and to many by one written as a list"):
        one = [relationship.name for relationship in self.order.relationships if relationship.leads_to_one]
        expect(one).to(equal(["belongsTo", "payment", "total"]))


# A type that sits in a folder of its parent (an increment in ``increments``), beside one a pattern's overlay gives a
# template of where its code goes (card bcdb56d26ba1: pml-web's aggregates were read at the template's quoted words).
_PLACED = """\
increment:
  path: increments
aggregate:
  - is: ddd.aggregate
  - path: "{boundedContext}/{sub-boundedContext}?/{aggregate}/"
"""


with description("a schema type that writes a path"):
    with before.all:
        self.types = Schema(_PLACED).types

    with context("written as a folder name"):
        with it("should sit its nodes in that folder of their parent"):
            expect(self.types["increment"].folder).to(equal("increments"))

    with context("written as a template of where a pattern's code goes"):
        with it("should sit its nodes in no folder, since the template names no part of their identity"):
            expect(self.types["aggregate"].folder).to(equal(""))
