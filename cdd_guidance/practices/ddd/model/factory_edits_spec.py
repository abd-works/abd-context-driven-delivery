"""The factories of an aggregate, added, renamed, moved, removed and set to create another root by DDD's node tools on the
bookshop: each edit is made once for its context, so each example only reads what it wrote, in the domain model, in its
draw.io and whiteboard drawings, and on the knowledge graph. A factory creates one root (``factory-is-complex-creation``),
is designed at the tactics fidelity, and is left off the aggregate view, the model fidelity's drawing, unless code
already declares it (``aggregate-view-only``)."""

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import ORDER_PY, AggregateViewDrawn, DomainOnGraph, EditedShop, refusal_of
from harness.guidance.node_tools import PracticeNodeTools

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
# The order code of the bookshop with its factory declared beside the root, as tactics writes it.
_ORDER_PY_WITH_FACTORY = ORDER_PY + '''

@factory
class OrderFactory:
    """Module: Ordering | custom · Order"""

    def create(self, title: Title) -> Order:
        raise NotImplementedError
'''


with description("the factories of an aggregate") as self:
    with context("with a factory added to an aggregate"):
        with before.all:
            self.edited = EditedShop("catalogue/book", "new_factory", "BookFactory")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card creating the aggregate's root"):
            expect(self.edited.shop.text).to(contain("#### BookFactory <<Factory>>\n\n------\n----\n+ create(): Book\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should be added by a tool of the tactics fidelity, not of the model"):
            tools = PracticeNodeTools(self.edited.shop.practice)
            expect(("aggregate.new_factory" in tools.of_fidelity("tactics"), "aggregate.new_factory" in tools.of_fidelity("model"))).to(equal((True, False)))

        with it("should leave it off the aggregate view in draw.io"):
            expect(self.edited.drawn.drawio).not_to(contain("Factory"))

        with it("should leave it off the aggregate view on the whiteboard"):
            expect(self.edited.drawn.whiteboard).not_to(contain("Factory"))

    with context("with a factory renamed"):
        with before.all:
            self.edited = EditedShop("ordering/order/order-factory", "rename", "OrderMaker")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card under the new name, still creating the root"):
            expect(self.edited.shop.text).to(contain("#### OrderMaker <<Factory>>\n\n------\n----\n+ create(title: Title): Order\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a factory moved under another aggregate"):
        with before.all:
            self.edited = EditedShop("ordering/order/order-factory", "move_under", "ordering/basket")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card in that aggregate"):
            basket = self.edited.shop.text.partition("### Basket\n")[2].partition("## Catalogue")[0]
            expect(basket).to(contain("#### OrderFactory <<Factory>>\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with a factory removed"):
        with before.all:
            self.edited = EditedShop("ordering/order/order-factory", "remove")

        with after.all:
            self.edited.shop.removed()

        with it("should take its card out of the domain model"):
            expect(self.edited.shop.text).not_to(contain("OrderFactory"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with the root a factory creates set to another"):
        with before.all:
            self.edited = EditedShop("ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/basket/basket")

        with after.all:
            self.edited.shop.removed()

        with it("should write its create operation answering that root"):
            expect(self.edited.shop.text).to(contain("#### OrderFactory <<Factory>>\n\n------\n----\n+ create(title: Title): Basket\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("that would create no root or more than one"):
        with before.all:
            self.shop = DomainOnGraph()

        with after.all:
            self.shop.removed()

        with it("should refuse taking off the root it creates, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/order-factory", "unlink", "creates", "ordering/order/order")).to(contain("creates one"))

        with it("should refuse a second root to create, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/order-factory", "link", "creates", "ordering/basket/basket")).to(contain("creates ordering/order/order already"))

        with it("should refuse creating an entity that is no root, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/order/payment")).to(contain("ordering/order/payment is a Entity"))

        with it("should refuse a factory in an aggregate with no root to create, writing no line"):
            expect(refusal_of(self.shop, "catalogue/shelf", "new_factory", "ShelfFactory")).to(contain("catalogue/shelf has no root yet"))

    with context("that code declares"):
        with before.all:
            self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY)
            self.drawn = AggregateViewDrawn(self.shop)

        with after.all:
            self.shop.removed()

        with it("should draw it on the aggregate view in draw.io"):
            expect(self.drawn.drawio).to(contain("<b>OrderFactory</b>"))

        with it("should draw it on the aggregate view on the whiteboard"):
            expect(self.drawn.whiteboard).to(contain("**OrderFactory**"))
