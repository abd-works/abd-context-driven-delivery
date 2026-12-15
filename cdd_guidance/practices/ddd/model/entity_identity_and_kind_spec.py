"""The identity of an entity and whether a block is an entity or a value object, set by DDD's node tools on the bookshop:
an entity and a root are known by exactly one identity property, and a value object by none. Each edit is made once for
its context, so each example only reads what it wrote, in the domain model, in its draw.io and whiteboard drawings, and
on the knowledge graph."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, DOCUMENT, ORDER_PY, DomainOnGraph, refusal_of
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0


class _EditedShop:
    """The bookshop once each edit, a path, a tool and its arguments, was made in turn, with how long they took and both
    drawings drawn again from the model the graph then holds."""

    def __init__(self, *edits: tuple) -> None:
        self.shop = DomainOnGraph()
        started = time.perf_counter()
        for path, tool, *arguments in edits:
            self.shop.edited(path, tool, *arguments)
        self.took = time.perf_counter() - started
        drawn = GraphDomainMap(self.shop.practice.reading).drawn([self.shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn)


with description("the identity of an entity and the kind of block it is") as self:
    with context("with an entity given the identity it holds among its other properties"):
        with before.all:
            self.edited = _EditedShop(("ordering/order/payment", "set_identity", "paymentId: PaymentId"))

        with after.all:
            self.edited.shop.removed()

        with it("should write the identity first on its card"):
            expect(self.edited.shop.text).to(contain("#### Payment <<Entity>>\n\n------\n+ paymentId: PaymentId\n+ amount: Money\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw the identity first in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("<b>Payment</b></p><hr size=\"1\"/><p style=\"margin:0px;margin-left:4px;font-size:10px;\">+ paymentId: PaymentId<br/>+ amount: Money"))

        with it("should draw the identity first on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("**Payment**\\n+ paymentId: PaymentId\\n+ amount: Money"))

    with context("with a root given another identity"):
        with before.all:
            self.edited = _EditedShop(("ordering/basket/basket", "set_identity", "customer: CustomerId"))

        with after.all:
            self.edited.shop.removed()

        with it("should write the new identity in place of the one it had"):
            expect(self.edited.shop.text).to(contain("#### Basket <<Aggregate Root>> <<Entity>>\n\n------\n+ customer: CustomerId\n----\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should draw the new identity on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("**Basket**\\n+ customer: CustomerId\\n– – –"))

    with context("with an entity made a value object"):
        with before.all:
            self.edited = _EditedShop(("ordering/order/payment", "set_stereotypes", ["Value Object"]))

        with after.all:
            self.edited.shop.removed()

        with it("should mark it a value object, its identity taken off, on its card"):
            expect(self.edited.shop.text).to(contain("#### Payment <<Value Object>>\n\n------\n+ amount: Money\n----\n+ refund(): Money\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it a value object with no identity in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("<<Value Object>></i><br/><b>Payment</b></p><hr size=\"1\"/><p style=\"margin:0px;margin-left:4px;font-size:10px;\">+ amount: Money<br/></p>"))

        with it("should draw it a value object with no identity on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Value Object»*\\n**Payment**\\n+ amount: Money\\n– – –"))

    with context("with a value object made an entity"):
        with before.all:
            self.edited = _EditedShop(("ordering/order/order-line", "set_stereotypes", ["Entity"]))

        with after.all:
            self.edited.shop.removed()

        with it("should mark it an entity known by an identity called after it, on its card"):
            expect(self.edited.shop.text).to(contain("#### OrderLine <<Entity>>\n\n------\n+ orderLineId: OrderLineId\n+ title: Title\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it an entity with its identity in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("<<Entity>></i><br/><b>OrderLine</b></p><hr size=\"1\"/><p style=\"margin:0px;margin-left:4px;font-size:10px;\">+ orderLineId: OrderLineId<br/>+ title: Title"))

        with it("should draw it an entity with its identity on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Entity»*\\n**OrderLine**\\n+ orderLineId: OrderLineId\\n+ title: Title"))

    with context("with a value object made an entity and a value object again"):
        with before.all:
            self.edited = _EditedShop(
                ("ordering/order/order-line", "set_stereotypes", ["Entity"]),
                ("ordering/order/order-line", "set_stereotypes", ["Value Object"]),
            )

        with after.all:
            self.edited.shop.removed()

        with it("should leave the document as it was"):
            expect(self.edited.shop.text).to(equal(BOOKSHOP))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

    with context("with an entity that already holds a property called after it, made a value object and an entity again"):
        with before.all:
            self.edited = _EditedShop(
                ("ordering/order/payment", "set_stereotypes", ["Value Object"]),
                ("ordering/order/payment", "set_stereotypes", ["Entity"]),
            )

        with after.all:
            self.edited.shop.removed()

        with it("should hold exactly one identity, written first"):
            expect(self.edited.shop.text).to(contain("#### Payment <<Entity>>\n\n------\n+ paymentId: PaymentId\n+ amount: Money\n----\n"))

    with context("with a value object holding an id and an identity called after it, made an entity"):
        with before.all:
            self.edited = _EditedShop(
                ("ordering/order/order-line", "new_member", "id: Id"),
                ("ordering/order/order-line", "new_member", "orderLineId: OrderLineId"),
                ("ordering/order/order-line", "set_stereotypes", ["Entity"]),
            )

        with after.all:
            self.edited.shop.removed()

        with it("should keep the identity called after it, the id taken off its card"):
            expect(self.edited.shop.text).to(contain("#### OrderLine <<Entity>>\n\n------\n+ title: Title\n+ orderLineId: OrderLineId\n\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

    with context("with a value object holding an id and an identity typed after it, made an entity"):
        with before.all:
            self.edited = _EditedShop(
                ("ordering/order/order-line", "new_member", "id: Id"),
                ("ordering/order/order-line", "new_member", "key: OrderLineId"),
                ("ordering/order/order-line", "set_stereotypes", ["Entity"]),
            )

        with after.all:
            self.edited.shop.removed()

        with it("should keep the identity typed after it, the id taken off its card"):
            expect(self.edited.shop.text).to(contain("#### OrderLine <<Entity>>\n\n------\n+ title: Title\n+ key: OrderLineId\n\n"))

    with context("with a root made a value object while its aggregate holds other parts"):
        with before.all:
            self.shop = DomainOnGraph()
            self.refusal = refusal_of(self.shop, "ordering/order/order", "set_stereotypes", ["Value Object"])

        with after.all:
            self.shop.removed()

        with it("should refuse it, naming the parts its aggregate still holds"):
            expect(self.refusal).to(contain("is the only root of ordering/order, which still holds"))

        with it("should leave its card and its identity as they were"):
            expect(self.shop.text).to(equal(BOOKSHOP))

    with context("with the only block of an aggregate, its root, made a value object"):
        with before.all:
            self.shop = DomainOnGraph(code=ORDER_PY, basket_code=BASKET_PY)
            self.refusal = refusal_of(self.shop, "ordering/basket/basket", "set_stereotypes", ["Value Object"])

        with after.all:
            self.shop.removed()

        with it("should refuse it, naming the aggregate it is the only root of"):
            expect(self.refusal).to(contain("ordering/basket/basket is the only root of ordering/basket"))

        with it("should leave its card and the code that declares it as they were"):
            expect((self.shop.text, (self.shop.root / BASKET_CODE).read_text(encoding="utf-8"))).to(equal((BOOKSHOP, BASKET_PY)))

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with a change log that made a value object an entity, replayed on the document as it was"):
        with before.all:
            self.made = _EditedShop(("ordering/order/order-line", "set_stereotypes", ["Entity"]))
            self.replayed = DomainOnGraph()
            for change in self.made.shop.practice.reading.graph.changes.after(0):
                self.replayed.tools_of(change.node_path).replay(change)

        with after.all:
            self.made.shop.removed()
            self.replayed.removed()

        with it("should hold exactly one identity, written first"):
            expect(self.replayed.text).to(contain("#### OrderLine <<Entity>>\n\n------\n+ orderLineId: OrderLineId\n+ title: Title\n\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.replayed.held).to(equal(self.replayed.read_afresh))
