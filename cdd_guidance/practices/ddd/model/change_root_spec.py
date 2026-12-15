"""aggregate.change_root on the bookshop whose Order aggregate holds two roots, Order and Payment, as a document can
before the one-root rule is kept: the edit is made once for the whole file, so each example only reads what it wrote."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# The bookshop whose Order aggregate holds two roots, Order and Payment.
_TWO_ROOTS = BOOKSHOP.replace("#### Payment <<Entity>>", "#### Payment <<Aggregate Root>> <<Entity>>")
# The two-root bookshop with a block of the Order aggregate already called PaymentRepository, the name the repository
# takes after Payment once Payment is the root.
_PAYMENT_REPOSITORY = "#### PaymentRepository <<Domain Service>>\n\n------\n----\n+ keep(payment: Payment): void\n\n"
_NAME_TAKEN = _TWO_ROOTS.replace("#### OrderPlaced <<Domain Event>>", _PAYMENT_REPOSITORY + "#### OrderPlaced <<Domain Event>>")
# The two-root bookshop whose repository keeps no root: its card writes no member of the root's type.
_KEEPS_NO_ROOT = _TWO_ROOTS.replace("+ << aggregation >> orders: Collection<Order>\n----\n+ load(orderId: OrderId): Order\n", "----\n+ count(): int\n")
# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0


with description("an aggregate holding two roots, whose root is changed to one of them") as self:
    with before.all:
        self.shop = DomainOnGraph(text=_TWO_ROOTS)
        self.linking = self.shop.root / "steps.md"
        self.linking.write_text(f"The [Order]({DOCUMENT}#order-aggregate-root-entity) and its [Payment]({DOCUMENT}#payment-aggregate-root-entity).\n", encoding="utf-8")
        started = time.perf_counter()
        self.shop.edited("ordering/order", "change_root", "ordering/order/payment")
        self.took = time.perf_counter() - started
        # Each drawing as a drawing beside the document is drawn again after the edit: from the model the graph holds.
        drawn = GraphDomainMap(self.shop.practice.reading).drawn
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn([self.shop.root / DOCUMENT]))))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn([self.shop.root / DOCUMENT]))

    with after.all:
        self.shop.removed()

    with it("should mark the root it names as the aggregate's root"):
        expect(self.shop.text).to(contain("#### Payment <<Aggregate Root>> <<Entity>>\n"))

    with it("should make the other root an entity inside the aggregate"):
        expect(self.shop.text).to(contain("#### Order <<Entity>>\n"))

    with it("should have the repository keep the root it names"):
        expect(self.shop.text).to(contain("+ load(paymentId: PaymentId): Payment\n"))

    with it("should have each link to a block whose heading it marks again lead to it"):
        expect(self.linking.read_text(encoding="utf-8")).to(equal(f"The [Order]({DOCUMENT}#order-entity) and its [Payment]({DOCUMENT}#payment-aggregate-root-entity).\n"))

    with it("should call the repository after the root it names"):
        expect(self.shop.text).to(contain("#### PaymentRepository <<Repository>>\n"))

    with it("should leave the knowledge graph holding what a read of the document gives"):
        expect(self.shop.held).to(equal(self.shop.read_afresh))

    with it("should answer within the target of one node edit"):
        expect(self.took).to(be_below(_EDIT_TARGET_S))

    with it("should draw the root it names as the root in the draw.io drawing"):
        expect(self.drawio).to(contain("<<Aggregate Root>> <<Entity>></i><br/><b>Payment</b>"))

    with it("should draw the other root as an entity in the draw.io drawing"):
        expect(self.drawio).to(contain("\"><<Entity>></i><br/><b>Order</b>"))

    with it("should draw the root it names as the root on the whiteboard"):
        expect(self.whiteboard).to(contain("*«Aggregate Root» «Entity»*\\n**Payment**"))

    with it("should draw the other root as an entity on the whiteboard"):
        expect(self.whiteboard).to(contain("*«Entity»*\\n**Order**"))

    with context("with a block already called as its repository would be after the root it names"):
        with before.all:
            self.taken = DomainOnGraph(text=_NAME_TAKEN)
            self.refusal = ""
            try:
                self.taken.edited("ordering/order", "change_root", "ordering/order/payment")
            except ValueError as refused:
                self.refusal = str(refused)

        with after.all:
            self.taken.removed()

        with it("should refuse the change naming the block that has the repository's new name"):
            expect(self.refusal).to(contain("ordering/order/payment-repository"))

        with it("should leave the document as it was"):
            expect(self.taken.text).to(equal(_NAME_TAKEN))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.taken.held).to(equal(self.taken.read_afresh))

    with context("with a repository that keeps no root"):
        with before.all:
            self.keeping = DomainOnGraph(text=_KEEPS_NO_ROOT)
            self.keeping.edited("ordering/order", "change_root", "ordering/order/payment")

        with after.all:
            self.keeping.removed()

        with it("should mark the root it names as the aggregate's root"):
            expect(self.keeping.text).to(contain("#### Payment <<Aggregate Root>> <<Entity>>\n"))

        with it("should have the repository keep the root it names"):
            expect(self.keeping.text).to(contain("+ load(paymentId: PaymentId): Payment\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.keeping.held).to(equal(self.keeping.read_afresh))
