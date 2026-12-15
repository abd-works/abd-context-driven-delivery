"""The factories of an aggregate, added, renamed, moved, removed and set to create another root by DDD's node tools on the
bookshop: each edit is made once for its context, so each example only reads what it wrote, in the domain model, in its
draw.io and whiteboard drawings, and on the knowledge graph. A factory creates one root (``factory-is-complex-creation``),
is designed at the tactics fidelity, and is left off the aggregate view, the model fidelity's drawing, unless code
already declares it (``aggregate-view-only``)."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, ORDER_PY, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap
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


class _Drawn:
    """The aggregate view of the bookshop's domain model in draw.io and on a whiteboard, drawn from the graph."""

    def __init__(self, shop: DomainOnGraph) -> None:
        drawn = GraphDomainMap(shop.practice.reading).drawn([shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn)


class _EditedShop:
    """The bookshop once one tool edited the node at path, with how long the edit took and its aggregate view drawn
    again from the model the graph then holds."""

    def __init__(self, path: str, tool: str, *arguments: object) -> None:
        self.shop = DomainOnGraph()
        started = time.perf_counter()
        self.shop.edited(path, tool, *arguments)
        self.took = time.perf_counter() - started
        self.drawn = _Drawn(self.shop)


def _refusal(shop: DomainOnGraph, path: str, tool: str, *arguments: object) -> str:
    """What the edit answers as its refusal, once the document is checked to hold no line it wrote; empty when the edit
    was not refused."""
    try:
        shop.edited(path, tool, *arguments)
    except ValueError as refused:
        return str(refused) if shop.text == BOOKSHOP else f"refused, but wrote: {shop.text}"
    return ""


with description("the factories of an aggregate") as self:
    with context("with a factory added to an aggregate"):
        with before.all:
            self.edited = _EditedShop("catalogue/book", "new_factory", "BookFactory")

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
            self.edited = _EditedShop("ordering/order/order-factory", "rename", "OrderMaker")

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
            self.edited = _EditedShop("ordering/order/order-factory", "move_under", "ordering/basket")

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
            self.edited = _EditedShop("ordering/order/order-factory", "remove")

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
            self.edited = _EditedShop("ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/basket/basket")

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
            expect(_refusal(self.shop, "ordering/order/order-factory", "unlink", "creates", "ordering/order/order")).to(contain("creates one"))

        with it("should refuse a second root to create, writing no line"):
            expect(_refusal(self.shop, "ordering/order/order-factory", "link", "creates", "ordering/basket/basket")).to(contain("creates ordering/order/order already"))

        with it("should refuse creating an entity that is no root, writing no line"):
            expect(_refusal(self.shop, "ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/order/payment")).to(contain("ordering/order/payment is a Entity"))

        with it("should refuse a factory in an aggregate with no root to create, writing no line"):
            expect(_refusal(self.shop, "catalogue/shelf", "new_factory", "ShelfFactory")).to(contain("catalogue/shelf has no root yet"))

    with context("that code declares"):
        with before.all:
            self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY)
            self.drawn = _Drawn(self.shop)

        with after.all:
            self.shop.removed()

        with it("should draw it on the aggregate view in draw.io"):
            expect(self.drawn.drawio).to(contain("<b>OrderFactory</b>"))

        with it("should draw it on the aggregate view on the whiteboard"):
            expect(self.drawn.whiteboard).to(contain("**OrderFactory**"))
