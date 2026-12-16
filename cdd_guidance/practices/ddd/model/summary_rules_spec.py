"""The rules a domain class's summary states: under each responsibility bullet, on the next line of the same bullet, one
sentence in italics, the business rule that governs that responsibility; at the summary's end, each in italics, the
invariants of the whole class. They are the class's invariants, read into the knowledge graph under the responsibility
they govern or under the class, and DDD's node tools write, reword and take them off there. A card that still lists its
invariants under **Invariants** is read the same, and written the new way at its next edit."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DomainOnGraph

_ORDER = "ordering/order/order"
_CARD = "#### Order <<Aggregate Root>> <<Entity>>\n\n"
_LINES = "- **Takes its [OrderLine](#orderline)s.** The Order holds a line for each book.\n"
_LINES_RULE = "  *An order holds at least one line.*\n"
_PAID = "- **Is paid by its [Payment](#payment).** The Order asks the Payment to refund it.\n"
_WHOLE = "*An order is placed once.*\n"
_SUMMARY = f"The *Order* is what a customer buys.\n\n{_LINES}{_LINES_RULE}{_PAID}\n{_WHOLE}\n"
# The bookshop whose Order sums itself up the way the domain model writes a class's summary.
_SHOP = BOOKSHOP.replace(_CARD, f"{_CARD}{_SUMMARY}", 1)
# The bookshop whose Order lists its invariant under **Invariants**, below its members, as models written before did.
_LISTED = "+ place(): OrderPlaced\n\n**Invariants**\n\n- An order is placed once.\n"
_OLD_SHOP = BOOKSHOP.replace(_CARD, f"{_CARD}The *Order* is what a customer buys.\n\n", 1).replace("+ place(): OrderPlaced\n", _LISTED, 1)
_TAKES_LINES = f"{_ORDER}/takes-its-order-lines"


def _under(shop: DomainOnGraph, path: str, kind: str) -> list:
    """The nodes of kind the graph hangs straight under the node at path, in their order."""
    return [each for each in shop.practice.reading.in_graph.edge_index.direct_children(shop.node(path)) if each.type == kind]


with description("the rules a domain class's summary states") as self:
    with context("with a summary read into the knowledge graph"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)

        with after.all:
            self.shop.removed()

        with it("should hold each responsibility bullet under its class, named by its bold words"):
            expect([each.name for each in _under(self.shop, _ORDER, "Responsibility")]).to(equal(["Takes its OrderLines", "Is paid by its Payment"]))

        with it("should hold the rule written under a bullet under that responsibility"):
            expect([each.name for each in _under(self.shop, _TAKES_LINES, "Invariant")]).to(equal(["An order holds at least one line."]))

        with it("should hold each rule of the whole class under the class"):
            expect([each.name for each in _under(self.shop, _ORDER, "Invariant")]).to(equal(["An order is placed once."]))

        with it("should keep the class's description as the card writes it"):
            expect(self.shop.node(_ORDER).get_fact("description")).to(equal(_SUMMARY.strip()))

    with context("with a card listing its invariants under **Invariants**"):
        with before.all:
            self.shop = DomainOnGraph(text=_OLD_SHOP)

        with after.all:
            self.shop.removed()

        with it("should hold each listed invariant under the class, as a rule of the whole class"):
            expect([each.name for each in _under(self.shop, _ORDER, "Invariant")]).to(equal(["An order is placed once."]))

    with context("with a rule given to a responsibility, worded anew and taken off"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            paid = f"{_ORDER}/is-paid-by-its-payment"
            self.texts = []
            self.shop.edited(_ORDER, "new_invariant", paid, "A payment is taken before the order is placed.")
            self.texts.append(self.shop.text)
            self.rules = [each.name for each in _under(self.shop, paid, "Invariant")]
            self.shop.edited(_ORDER, "edit_invariant", paid, "A payment is taken before the order is placed.", "A payment is taken in full before the order is placed.")
            self.texts.append(self.shop.text)
            self.shop.edited(_ORDER, "remove_invariant", paid, "A payment is taken in full before the order is placed.")
            self.texts.append(self.shop.text)

        with after.all:
            self.shop.removed()

        with it("should write it in italics on the next line of that bullet, then as it is worded, then no more"):
            expect(self.texts).to(equal([_SHOP.replace(_PAID, f"{_PAID}  *{rule}*\n") for rule in ("A payment is taken before the order is placed.", "A payment is taken in full before the order is placed.")] + [_SHOP]))

        with it("should hold the rule under the responsibility it governs"):
            expect(self.rules).to(equal(["A payment is taken before the order is placed."]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with a rule of the whole class given"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            self.shop.edited(_ORDER, "new_invariant", _ORDER, "An order is never placed empty.")

        with after.all:
            self.shop.removed()

        with it("should write it in italics at the summary's end, after the rules the class has"):
            expect(self.shop.text).to(equal(_SHOP.replace(_WHOLE, f"{_WHOLE}*An order is never placed empty.*\n")))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with a responsibility given to the class, then taken off with its rules"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            self.texts = []
            self.shop.edited(_ORDER, "new_responsibility", "Is shipped by its [Shipment](#shipment).", "The Order asks the Shipment to send it.")
            self.texts.append(self.shop.text)
            self.named = [each.name for each in _under(self.shop, _ORDER, "Responsibility")]
            self.shop.edited(_ORDER, "remove_responsibility", _TAKES_LINES)
            self.texts.append(self.shop.text)

        with after.all:
            self.shop.removed()

        with it("should write it in bold as a bullet after the bullets the class has, then take a bullet off with the rules under it"):
            shipped = "- **Is shipped by its [Shipment](#shipment).** The Order asks the Shipment to send it.\n"
            expect(self.texts).to(equal([_SHOP.replace(_PAID, f"{_PAID}{shipped}"), _SHOP.replace(_PAID, f"{_PAID}{shipped}").replace(f"{_LINES}{_LINES_RULE}", "")]))

        with it("should hold the new responsibility under the class, named by its bold words"):
            expect(self.named).to(equal(["Takes its OrderLines", "Is paid by its Payment", "Is shipped by its Shipment"]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with the class renamed"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            self.shop.edited(_ORDER, "rename", "Purchase")

        with after.all:
            self.shop.removed()

        with it("should hold each rule under the responsibility it governs, by the class's new path"):
            expect([each.name for each in _under(self.shop, "ordering/order/purchase/takes-its-order-lines", "Invariant")]).to(equal(["An order holds at least one line."]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with a rule given to a responsibility the class does not have"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            try:
                self.shop.edited(_ORDER, "new_invariant", f"{_ORDER}/ships-itself", "Never.")
                self.refusal = ""
            except ValueError as refused:
                self.refusal = str(refused)

        with after.all:
            self.shop.removed()

        with it("should be refused, naming the responsibilities the class has"):
            expect(self.refusal).to(contain(_TAKES_LINES))

        with it("should leave the document as it was"):
            expect(self.shop.text).to(equal(_SHOP))

    with context("with a card listing its invariants under **Invariants** edited"):
        with before.all:
            self.shop = DomainOnGraph(text=_OLD_SHOP)
            self.shop.edited(_ORDER, "new_invariant", _ORDER, "An order is never placed empty.")

        with after.all:
            self.shop.removed()

        with it("should write every rule of the whole class at the summary's end, and no **Invariants** list"):
            expect(self.shop.text).to(contain(f"{_CARD}The *Order* is what a customer buys.\n\n{_WHOLE}*An order is never placed empty.*\n\n------"))

        with it("should list no invariant below the card's members any more"):
            expect(self.shop.text).not_to(contain("**Invariants**"))

    with context("with another edit of a class whose summary states rules"):
        with before.all:
            self.shop = DomainOnGraph(text=_SHOP)
            self.shop.edited(_ORDER, "new_member", "cancel(): void")

        with after.all:
            self.shop.removed()

        with it("should keep every line of the summary as it was written, each rule set in under its bullet"):
            expect(self.shop.text).to(contain(f"{_CARD}{_SUMMARY}------"))
