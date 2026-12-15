"""The entities and value objects of an aggregate, added and moved by DDD's node tools on the bookshop: each edit is made
once for its context, so each example only reads what it wrote, in the domain model, in its draw.io and whiteboard
drawings, and on the knowledge graph. An aggregate whose classes code declares refuses what code cannot write yet,
naming the Class tools card that writes it."""

import html
import time

from expects import be_below, be_none, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, CODE, DOCUMENT, ORDER_PY, DomainOnGraph, DomainOpenedByNames
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import Aggregate
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0


class _EditedShop:
    """The bookshop once one tool edited the node at path, with how long the edit took and both drawings drawn again from
    the model the graph then holds."""

    def __init__(self, path: str, tool: str, *arguments: object) -> None:
        self.shop = DomainOnGraph()
        started = time.perf_counter()
        self.shop.edited(path, tool, *arguments)
        self.took = time.perf_counter() - started
        drawn = GraphDomainMap(self.shop.practice.reading).drawn([self.shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn)


def _refusal(edit: object) -> str:
    """What edit, a call that should be refused, answers as its refusal; empty when it was not refused."""
    try:
        edit()
    except ValueError as refused:
        return str(refused)
    return ""


with description("the entities and value objects of an aggregate") as self:
    with context("with an entity added just before another block"):
        with before.all:
            self.edited = _EditedShop("ordering/order", "new_entity", "Parcel", "parcelId: ParcelId", "What is sent.", "ordering/order/payment")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card with its identity just before that block"):
            expect(self.edited.shop.text).to(contain("#### Parcel <<Entity>>\n\nWhat is sent.\n\n------\n+ parcelId: ParcelId\n\n#### Payment"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("<<Entity>></i><br/><b>Parcel</b>"))

        with it("should draw it on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Entity»*\\n**Parcel**"))

    with context("with a value object added"):
        with before.all:
            self.edited = _EditedShop("ordering/order", "new_value_object", "Discount", "What is taken off.")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card last in the aggregate"):
            expect(self.edited.shop.text).to(contain("#### Discount <<Value Object>>\n\nWhat is taken off.\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("<<Value Object>></i><br/><b>Discount</b>"))

        with it("should draw it on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Value Object»*\\n**Discount**"))

    with context("with the first block added to an aggregate that holds none"):
        with before.all:
            self.edited = _EditedShop("catalogue/shelf", "new_value_object", "Label")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card under the aggregate's words"):
            expect(self.edited.shop.text).to(contain("A shelf keeps the books on sale.\n\n#### Label <<Value Object>>\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should draw it on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Value Object»*\\n**Label**"))

    with context("with an entity moved to another aggregate"):
        with before.all:
            self.edited = _EditedShop("ordering/order/payment", "move_under", "ordering/basket")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card in the other aggregate"):
            expect(self.edited.shop.text).to(contain("+ empty(): void\n\n#### Payment <<Entity>>\n"))

        with it("should take its card from the aggregate it was in"):
            expect(self.edited.shop.text.count("#### Payment <<Entity>>")).to(equal(1))

        with it("should hold it under the other aggregate alone on the knowledge graph"):
            expect((self.edited.shop.node("ordering/order/payment"), self.edited.shop.node("ordering/basket/payment").type)).to(equal((None, "Entity")))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it in the other aggregate on the whiteboard"):
            expect(self.edited.whiteboard).to(contain("*«Entity»*\\n**Payment**"))

    with context("with a value object moved to another aggregate"):
        with before.all:
            self.edited = _EditedShop("ordering/order/order-line", "move_under", "ordering/basket")

        with after.all:
            self.edited.shop.removed()

        with it("should write its card in the other aggregate"):
            expect(self.edited.shop.text).to(contain("+ empty(): void\n\n#### OrderLine <<Value Object>>\n"))

        with it("should take its card from the aggregate it was in"):
            expect(self.edited.shop.text.count("#### OrderLine <<Value Object>>")).to(equal(1))

        with it("should hold it under the other aggregate alone on the knowledge graph"):
            expect(self.edited.shop.node("ordering/order/order-line")).to(be_none)

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

    with context("of an aggregate whose classes code declares"):
        with before.all:
            self.shop = DomainOnGraph(code=ORDER_PY)
            self.by_folder = _refusal(lambda: self.shop.edited("ordering/order", "new_entity", "Parcel", "parcelId: ParcelId"))
            by_document = Aggregate.from_graph_node(self.shop.node("ordering/order"), self.shop.practice, DOCUMENT)
            self.by_document = _refusal(lambda: by_document.new_value_object("Discount"))
            order = DomainClass.from_graph_node(self.shop.node("ordering/order/order"), self.shop.practice, DOCUMENT)
            self.beside_root = _refusal(lambda: order.new_class_after("Parcel", ["Entity"]))
            line = DomainClass.from_graph_node(self.shop.node("ordering/order/order-line"), self.shop.practice, DOCUMENT)
            self.moved = _refusal(lambda: line.move_under("ordering/basket"))
            self.beside = self.shop.text
            self.shop.edited("ordering/basket", "new_value_object", "Voucher")

        with after.all:
            self.shop.removed()

        with it("should refuse a new entity named by its folder, naming the card that writes a new class in code"):
            expect(self.by_folder).to(contain(CODE, "Class tools card 5f6847ca70a3"))

        with it("should refuse a new value object named by its document, naming the card that writes a new class in code"):
            expect(self.by_document).to(contain(CODE, "Class tools card 5f6847ca70a3"))

        with it("should refuse an entity added beside a block, naming the card that writes a new class in code"):
            expect(self.beside_root).to(contain(CODE, "Class tools card 5f6847ca70a3"))

        with it("should refuse to move a block code declares to an aggregate no code declares, its class having no file to go to"):
            expect(self.moved).to(contain(CODE, "no code declares a class of ordering/basket"))

        with it("should write nothing of what it refused"):
            expect(self.beside).to(equal(BOOKSHOP))

        with it("should take a new value object in an aggregate no code declares"):
            expect(self.shop.text).to(contain("#### Voucher <<Value Object>>\n"))

    with context("with a value object code declares, named by its card, moved to another aggregate code declares"):
        with before.all:
            self.shop = DomainOnGraph(code=ORDER_PY, basket_code=BASKET_PY)
            line = DomainClass.from_graph_node(self.shop.node("ordering/order/order-line"), self.shop.practice, DOCUMENT)
            line.move_under("ordering/basket", "ordering/basket/basket")

        with after.all:
            self.shop.removed()

        with it("should move its class and its card to the other aggregate"):
            basket = (self.shop.root / BASKET_CODE).read_text(encoding="utf-8")
            expect(["class OrderLine" in self.shop.code, "class OrderLine:\n    \"\"\"Module: Ordering | custom · Basket\"\"\"\n" in basket, "before an order.\n\n#### OrderLine <<Value Object>>\n" in self.shop.text]).to(equal([False, True, True]))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with a value object code declares moved, in a graph that has not read the other aggregate's code yet"):
        with before.all:
            self.shop = DomainOpenedByNames(code=ORDER_PY, basket_code=BASKET_PY)
            self.shop.edited("ordering/order/order-line", "move_under", "ordering/basket")

        with after.all:
            self.shop.removed()

        with it("should read that code and move its class there"):
            expect(["class OrderLine" in self.shop.code, "class OrderLine" in (self.shop.root / BASKET_CODE).read_text(encoding="utf-8")]).to(equal([False, True]))
