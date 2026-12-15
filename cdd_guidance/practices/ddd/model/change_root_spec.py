"""aggregate.change_root on the bookshop whose Order aggregate holds two roots, Order and Payment, as a document can
before the one-root rule is kept: the edit is made once for the whole file, so each example only reads what it wrote."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# The bookshop whose Order aggregate holds two roots, Order and Payment.
_TWO_ROOTS = BOOKSHOP.replace("#### Payment <<Entity>>", "#### Payment <<Aggregate Root>> <<Entity>>")
# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0


with description("an aggregate holding two roots, whose root is changed to one of them") as self:
    with before.all:
        self.shop = DomainOnGraph(text=_TWO_ROOTS)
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
