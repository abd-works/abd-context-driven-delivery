"""A class's concepts: the parts of its responsibility its members serve, each named as its responsibility bullet names
it. A concept groups the members that serve it; they stay the class's own, so a lookup by class and member name never
goes through a concept. Every format reads the names it writes into the class's concepts, and every copy of the class
carries them."""

from expects import be, be_none, be_true, equal, expect
from mamba import before, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonOoadClass
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property


def _cart() -> OoadClass:
    """The bookshop's Cart: its id first, under no concept, then lines and addLine under Lines, total and applyVoucher
    under Price."""
    cart = OoadClass("Cart", 1)
    cart.properties = [Property("id", 1, "str"), Property("lines", 2, "list[Line]"), Property("total", 3, "int")]
    cart.operations = [Operation("addLine", 1, "Line"), Operation("applyVoucher", 2)]
    lines, price = cart.concept_named("Lines"), cart.concept_named("Price")
    lines.group(cart.properties[1])
    lines.group(cart.operations[0])
    price.group(cart.properties[2])
    price.group(cart.operations[1])
    return cart


def _member(oclass: OoadClass, name: str):
    return next(member for member in [*oclass.properties, *oclass.operations] if member.name == name)


with description("a class's concepts") as self:
    with description("on a class whose members serve two concepts"):
        with before.each:
            self.cart = _cart()

        with it("should hold its concepts in the order each first came"):
            expect([concept.name for concept in self.cart.concepts]).to(equal(["Lines", "Price"]))

        with it("should answer the concept it holds of a name, rather than make a second"):
            expect(self.cart.concept_named("Lines")).to(be(self.cart.concepts[0]))

        with it("should group the members that serve each concept"):
            expect([member.name for member in self.cart.concepts[0].members]).to(equal(["lines", "addLine"]))

        with it("should give each grouped member the concept it serves"):
            expect(_member(self.cart, "addLine").concept).to(be(self.cart.concepts[0]))

        with it("should leave the member written before any concept under none"):
            expect(_member(self.cart, "id").concept).to(be_none)

        with it("should keep each grouped member the class's own"):
            expect(self.cart.declares(_member(self.cart, "addLine"))).to(be_true)

    with description("on a class whose member moves to another concept"):
        with before.each:
            self.cart = _cart()
            self.cart.concept_named("Price").group(_member(self.cart, "lines"))

        with it("should group the member under the concept it serves now"):
            expect([member.name for member in self.cart.concept_named("Price").members]).to(equal(["total", "applyVoucher", "lines"]))

        with it("should take the member out of the concept it served before"):
            expect([member.name for member in self.cart.concept_named("Lines").members]).to(equal(["addLine"]))

    with description("on a copy of the class"):
        with before.each:
            self.copy = _cart().clone()

        with it("should hold the same concepts"):
            expect([concept.name for concept in self.copy.concepts]).to(equal(["Lines", "Price"]))

        with it("should group the copy's own members"):
            expect(self.copy.concept_named("Lines").members[1]).to(be(_member(self.copy, "addLine")))

    with description("on the class another format's class is translated from"):
        with before.each:
            self.translated = JsonOoadClass("Cart", 1)
            self.translated.translate_from(_cart())

        with it("should group the translated class's members by the same concepts"):
            expect([(member.name, member.concept.name) for member in self.translated.concept_named("Price").members]).to(
                equal([("total", "Price"), ("applyVoucher", "Price")]))

        with it("should read the concepts back from the record each member writes"):
            read = JsonOoadClass.from_record(_cart().as_record(), 1)
            expect([(concept.name, [member.name for member in concept.members]) for concept in read.concepts]).to(
                equal([("Lines", ["lines", "addLine"]), ("Price", ["total", "applyVoucher"])]))

    with description("on a class a practice adopts into its graph"):
        with before.each:
            graph = Graph()
            self.practice = graph.practices.named("clean_engineering")
            self.cart = _cart()
            self.cart.join(self.practice)
            self.edges = graph.edges

        with it("should hold each concept as a node under the class"):
            expect([edge.child for edge in self.edges.from_parent("concepts", self.cart)]).to(equal(list(self.cart.concepts)))

        with it("should record an edge from each concept to each member it groups"):
            expect([edge.child.name for edge in self.edges.from_parent("groups", self.cart.concept_named("Lines"))]).to(equal(["lines", "addLine"]))

        with it("should keep the edge from the class to each member"):
            expect([edge.child.name for edge in self.edges.from_parent("participants", self.cart)]).to(
                equal(["id", "lines", "total", "addLine", "applyVoucher"]))
