"""The specifications of an aggregate, added, renamed, moved, removed and set to judge another domain object by DDD's
node tools on the bookshop: each edit is made once for its context, so each example only reads what it wrote, in the
domain model, in its draw.io and whiteboard drawings, and on the knowledge graph. A specification judges one entity or
value object (``specification-is-reusable-rule``), reaching another aggregate only by its root
(``members-composed-by-root``); it is designed at the tactics fidelity and left off the aggregate view, the model
fidelity's drawing, unless code already declares it (``aggregate-view-only``)."""

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, BOTH_FILES, ORDER_PY, AggregateViewDrawn, DomainOnGraph, EditedShop, refusal_of
from harness.guidance.node_tools import PracticeNodeTools

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
# The order code of the bookshop with its specification declared beside the root, as tactics writes it.
_ORDER_PY_WITH_SPECIFICATION = ORDER_PY + '''

@specification
class BigOrder:
    """Module: Ordering | custom · Order"""

    def isSatisfiedBy(self, order: Order) -> bool:
        raise NotImplementedError
'''


with description("the specifications of an aggregate") as self:
    with context("with a specification added to an aggregate"):
        with before.all:
            self.edited = EditedShop("catalogue/book", "new_specification", "CheapBook")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card judging the aggregate's root"):
            expect(self.edited.shop.text).to(contain("#### CheapBook <<Specification>>\n\n------\n----\n+ isSatisfiedBy(book: Book): boolean\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should be added by a tool of the tactics fidelity, not of the model"):
            tools = PracticeNodeTools(self.edited.shop.practice)
            expect(("aggregate.new_specification" in tools.of_fidelity("tactics"), "aggregate.new_specification" in tools.of_fidelity("model"))).to(equal((True, False)))

        with it("should leave it off the aggregate view in draw.io"):
            expect(self.edited.drawn.drawio).not_to(contain("Specification"))

        with it("should leave it off the aggregate view on the whiteboard"):
            expect(self.edited.drawn.whiteboard).not_to(contain("Specification"))

    with context("with a specification added judging a value object"):
        with before.all:
            self.edited = EditedShop("ordering/order", "new_specification", "LongLine", "ordering/order/order-line")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card judging that value object"):
            expect(self.edited.shop.text).to(contain("#### LongLine <<Specification>>\n\n------\n----\n+ isSatisfiedBy(orderLine: OrderLine): boolean\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a specification renamed"):
        with before.all:
            self.edited = EditedShop("ordering/order/big-order", "rename", "LargeOrder")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card under the new name, still judging what it judged"):
            expect(self.edited.shop.text).to(contain("#### LargeOrder <<Specification>>\n\n------\n----\n+ isSatisfiedBy(order: Order): boolean\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a specification moved under another aggregate"):
        with before.all:
            self.edited = EditedShop("ordering/order/big-order", "move_under", "ordering/basket")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card in that aggregate, still judging what it judged"):
            basket = self.edited.shop.text.partition("### Basket\n")[2].partition("## Catalogue")[0]
            expect(basket).to(contain("#### BigOrder <<Specification>>\n\n------\n----\n+ isSatisfiedBy(order: Order): boolean\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a specification removed"):
        with before.all:
            self.edited = EditedShop("ordering/order/big-order", "remove")

        with after.all:
            self.edited.shop.removed()

        with it("should take its card out of the domain model"):
            expect(self.edited.shop.text).not_to(contain("BigOrder"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with what a specification judges set to another"):
        with before.all:
            self.edited = EditedShop("ordering/order/big-order", "relink", "judges", "ordering/order/order", "ordering/order/payment")

        with after.all:
            self.edited.shop.removed()

        with it("should write its isSatisfiedBy operation taking that domain object"):
            expect(self.edited.shop.text).to(contain("#### BigOrder <<Specification>>\n\n------\n----\n+ isSatisfiedBy(payment: Payment): boolean\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with what a specification judges taken off it, which its schema lets it go without"):
        with before.all:
            self.edited = EditedShop("ordering/order/big-order", "unlink", "judges", "ordering/order/order")

        with after.all:
            self.edited.shop.removed()

        with it("should write its isSatisfiedBy operation taking nothing"):
            expect(self.edited.shop.text).to(equal(BOOKSHOP.replace("isSatisfiedBy(order: Order)", "isSatisfiedBy()")))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should have that operation take the domain object it is linked to again"):
            self.edited.shop.edited("ordering/order/big-order", "link", "judges", "ordering/order/order")
            expect((self.edited.shop.text, self.edited.shop.held)).to(equal((BOOKSHOP, self.edited.shop.read_afresh)))

    with context("that would judge more than one, or what it may not reach"):
        with before.all:
            self.shop = DomainOnGraph()
            # A specification of the basket, which the examples below try to have judge an entity inside the order.
            self.shop.edited("ordering/basket", "new_specification", "FullBasket")

        with after.all:
            self.shop.removed()

        with it("should refuse a second domain object to judge, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/big-order", "link", "judges", "ordering/order/payment")).to(contain("judges leads to [Order](#ordering/order/order) already"))

        with it("should refuse judging a block that is no entity or value object, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/big-order", "relink", "judges", "ordering/order/order", "ordering/order/order-repository")).to(contain("ordering/order/order-repository is a Repository"))

        with it("should refuse judging an entity inside another aggregate, naming its root, writing no line"):
            expect(refusal_of(self.shop, "ordering/basket/full-basket", "relink", "judges", "ordering/basket/basket", "ordering/order/payment")).to(contain("Payment is inside ordering/order, which is entered only by its root, ordering/order/order"))

        with it("should refuse adding one judging an entity inside another aggregate, writing no line"):
            expect(refusal_of(self.shop, "ordering/basket", "new_specification", "PaidBasket", "ordering/order/payment")).to(contain("Payment is inside ordering/order, which is entered only by its root, ordering/order/order"))

        with it("should refuse a specification in an aggregate with no root to judge, writing no line"):
            expect(refusal_of(self.shop, "catalogue/shelf", "new_specification", "FullShelf")).to(contain("catalogue/shelf has no root yet"))

    with context("that code declares"):
        with before.all:
            self.shop = DomainOnGraph(code=_ORDER_PY_WITH_SPECIFICATION)
            self.drawn = AggregateViewDrawn(self.shop)

        with after.all:
            self.shop.removed()

        with it("should draw it on the aggregate view in draw.io"):
            expect(self.drawn.drawio).to(contain("<b>BigOrder</b>"))

        with it("should draw it on the aggregate view on the whiteboard"):
            expect(self.drawn.whiteboard).to(contain("**BigOrder**"))

    with context("in an aggregate whose classes code declares"):
        with context("with a specification added"):
            with before.all:
                self.edited = EditedShop("ordering/order", "new_specification", "PaidOrder", code=ORDER_PY, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should declare its class after the aggregate's classes, with its decorator and isSatisfiedBy judging the root"):
                expect(self.edited.shop.code).to(equal(_ORDER_PY_WITH_SPECIFICATION.replace("class BigOrder:", "class PaidOrder:")))

            with it("should write its card in the domain model"):
                expect(self.edited.shop.text).to(contain("#### PaidOrder <<Specification>>\n\n------\n----\n+ isSatisfiedBy(order: Order): boolean\n"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with a specification its code declares renamed"):
            with before.all:
                self.edited = EditedShop("ordering/order/big-order", "rename", "LargeOrder", code=_ORDER_PY_WITH_SPECIFICATION, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should rename its class in the code"):
                expect(self.edited.shop.code).to(equal(_ORDER_PY_WITH_SPECIFICATION.replace("class BigOrder:", "class LargeOrder:")))

            with it("should rename its card in the domain model"):
                expect(self.edited.shop.text).to(contain("#### LargeOrder <<Specification>>\n"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with context("with what a specification its code declares judges set to another"):
            with before.all:
                self.edited = EditedShop(
                    "ordering/order/big-order", "relink", "judges", "ordering/order/order", "ordering/order/payment",
                    code=_ORDER_PY_WITH_SPECIFICATION, formats=BOTH_FILES,
                )

            with after.all:
                self.edited.shop.removed()

            with it("should write its isSatisfiedBy taking that domain object in the code"):
                expect(self.edited.shop.code).to(contain("    def isSatisfiedBy(self, payment: Payment) -> bool:\n"))

            with it("should write its isSatisfiedBy taking that domain object on its card"):
                expect(self.edited.shop.text).to(contain("#### BigOrder <<Specification>>\n\n------\n----\n+ isSatisfiedBy(payment: Payment): boolean\n"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with context("with a specification whose code reads what it judges"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_SPECIFICATION.replace("-> bool:\n        raise NotImplementedError", "-> bool:\n        return order.total() > 5"), formats=BOTH_FILES)
                self.before = self.shop.texts()
                self.refusal = refusal_of(self.shop, "ordering/order/big-order", "relink", "judges", "ordering/order/order", "ordering/order/payment")

            with after.all:
                self.shop.removed()

            with it("should refuse another domain object in its place, naming the line"):
                expect(self.refusal).to(contain(": return order.total() > 5"))

            with it("should leave the domain model and the code as they were"):
                expect(self.shop.texts()).to(equal(self.before))

        with context("with a specification its code declares removed"):
            with before.all:
                self.edited = EditedShop("ordering/order/big-order", "remove", code=_ORDER_PY_WITH_SPECIFICATION, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should take its class out of the code, its decorator with it"):
                expect(self.edited.shop.code).to(equal(ORDER_PY))

            with it("should take its card out of the domain model"):
                expect(self.edited.shop.text).not_to(contain("BigOrder"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))
