"""The entities an entity or a root associates with, added, changed and taken off by DDD's node tools on the bookshop
(domain-class.link, relink and unlink of associates): each edit is made once for its context, so each example only reads
what it wrote, in the domain model, in its draw.io and whiteboard drawings, and on the knowledge graph. An aggregate is
entered by its root alone, so an entity inside another aggregate is refused."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_ASSOCIATES = "associates"


class _LinkedShop:
    """The bookshop once one link tool edited the associates of the block at path, with how long the edit took, both
    drawings drawn again from the model the graph then holds, and what it refused, if it refused."""

    def __init__(self, path: str, tool: str, *arguments: str) -> None:
        self.shop = DomainOnGraph()
        self.path, self.refusal = path, ""
        started = time.perf_counter()
        try:
            self.shop.edited(path, tool, _ASSOCIATES, *arguments)
        except ValueError as refused:
            self.refusal = str(refused)
        self.took = time.perf_counter() - started
        drawn = GraphDomainMap(self.shop.practice.reading).drawn([self.shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn)

    @property
    def associates(self) -> list[str]:
        """The path of each block of Ordering the graph has the block at path associate with. Order's root associates
        with Book's too, through the integration its aggregate writes, which no link tool edits."""
        in_graph = self.shop.practice.reading.in_graph
        linked = [edge.child.path for edge in in_graph.edge_index.from_parent(_ASSOCIATES, self.shop.node(self.path))]
        return [path for path in linked if path.startswith("ordering/")]


with description("the entities an entity associates with"):
    with context("with an entity linked to the root of another aggregate"):
        with before.all:
            self.linked = _LinkedShop("ordering/order/payment", "link", "ordering/basket/basket")

        with after.all:
            self.linked.shop.removed()

        with it("should write the association on its card"):
            expect(self.linked.shop.text).to(contain("+ paymentId: PaymentId\n+ << association >> basket: Basket\n----\n+ refund(): Money"))

        with it("should hold the association on the knowledge graph"):
            expect(self.linked.associates).to(equal(["ordering/basket/basket"]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.linked.shop.held).to(equal(self.linked.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.linked.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw the association in the draw.io drawing"):
            expect(self.linked.drawio).to(contain('value="basket"'))

        with it("should draw the association on the whiteboard"):
            expect(self.linked.whiteboard).to(contain('"label": "basket"'))

    with context("with a root's associate relinked to another"):
        with before.all:
            self.linked = _LinkedShop("ordering/order/order", "relink", "ordering/order/payment", "ordering/basket/basket")

        with after.all:
            self.linked.shop.removed()

        with it("should write the other entity in place of the one it named"):
            expect(self.linked.shop.text).to(contain("+ << composition >> lines: OrderLine\n+ << association >> basket: Basket\n----\n+ place(): OrderPlaced"))

        with it("should hold only the other entity's association on the knowledge graph"):
            expect(self.linked.associates).to(equal(["ordering/basket/basket"]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.linked.shop.held).to(equal(self.linked.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.linked.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw the other entity on the whiteboard"):
            expect(self.linked.whiteboard).to(contain('"label": "basket"'))

    with context("with a root's associate unlinked"):
        with before.all:
            self.linked = _LinkedShop("ordering/order/order", "unlink", "ordering/order/payment")

        with after.all:
            self.linked.shop.removed()

        with it("should take the association off its card"):
            expect(self.linked.shop.text).to(contain("+ << composition >> lines: OrderLine\n----\n+ place(): OrderPlaced"))

        with it("should hold no association on the knowledge graph"):
            expect(self.linked.associates).to(equal([]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.linked.shop.held).to(equal(self.linked.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.linked.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw no association on the whiteboard"):
            expect(self.linked.whiteboard).not_to(contain('"label": "payment"'))

    with context("with a root linked to an entity inside another aggregate"):
        with before.all:
            self.linked = _LinkedShop("ordering/basket/basket", "link", "ordering/order/payment")

        with after.all:
            self.linked.shop.removed()

        with it("should refuse it, naming the root that aggregate is entered by"):
            expect(self.linked.refusal).to(contain("Payment is inside ordering/order", "entered only by its root, ordering/order/order"))

        with it("should write nothing of what it refused"):
            expect(self.linked.shop.text).to(equal(BOOKSHOP))
