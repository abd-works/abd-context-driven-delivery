"""The factories of an aggregate, added, renamed, moved, removed and set to create another root by DDD's node tools on the
bookshop: each edit is made once for its context, so each example only reads what it wrote, in the domain model, in its
draw.io and whiteboard drawings, and on the knowledge graph. A factory creates one root (``factory-is-complex-creation``),
is designed at the tactics fidelity, and is left off the aggregate view, the model fidelity's drawing, unless code
already declares it (``aggregate-view-only``)."""

from expects import be_below, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from cdd_guidance.practices.ddd.model.block_in_code import BlockInCode
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, BOTH_FILES, CODE, DOCUMENT, ORDER_PY, AggregateViewDrawn, DomainOnGraph, EditedShop, refusal_of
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
# The order code of the bookshop in TypeScript, with its factory.
_ORDER_TS = "ordering/order/order.ts"
_ORDER_TS_WITH_FACTORY = """/** Module: Ordering | custom · Order */
@AggregateRoot()
@Entity()
export class Order {
  orderId: OrderId;
}

/** Module: Ordering | custom · Order */
@Factory()
export class OrderFactory {
  create(title: Title): Order {
    throw new Error('not implemented');
  }
}
"""
_IN_TYPESCRIPT = {"model": ["markdown"], "tactics": ["typescript"]}
# Basket's code once OrderFactory joined it: after its own class, the root it creates imported from Order's code.
_BASKET_PY_WITH_FACTORY = (BASKET_PY + _ORDER_PY_WITH_FACTORY.removeprefix(ORDER_PY).replace("custom · Order", "custom · Basket")).replace(
    "annotations\n", "annotations\n\nfrom ordering.order.order import Order\n", 1
)
# The class aggregate.new_factory declares for GiftFactory after the classes of the code of Order, as tactics writes it.
_GIFT_FACTORY_PY = '''

@factory
class GiftFactory:
    """Module: Ordering | custom · Order"""

    def create(self) -> Order:
        raise NotImplementedError
'''
# What a person writes below the last class of Order's code: a comment on it, and a function under a decorator of its own.
_COMMENT = "a line keeps only its title"
_DECORATED = "\n\n@cached\ndef titles() -> list[Title]:\n    return []\n"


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

    with context("with the root a factory creates taken off it"):
        with before.all:
            self.edited = EditedShop("ordering/order/order-factory", "unlink", "creates", "ordering/order/order")

        with after.all:
            self.edited.shop.removed()

        with it("should write its create operation answering nothing, with what it took as it was"):
            expect(self.edited.shop.text).to(equal(BOOKSHOP.replace("+ create(title: Title): Order\n", "+ create(title: Title): void\n")))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should have that operation answer the root it is linked to again, with no second one beside it"):
            self.edited.shop.edited("ordering/order/order-factory", "link", "creates", "ordering/order/order")
            expect((self.edited.shop.text, self.edited.shop.held)).to(equal((BOOKSHOP, self.edited.shop.read_afresh)))

    with context("with the root a factory creates taken off it, whose class code declares"):
        with before.all:
            self.shops, self.written = {}, {}
            self.code = {"python": _ORDER_PY_WITH_FACTORY, "typescript": _ORDER_TS_WITH_FACTORY}
            for language, code, formats in (("python", {CODE: _ORDER_PY_WITH_FACTORY}, BOTH_FILES), ("typescript", {_ORDER_TS: _ORDER_TS_WITH_FACTORY}, _IN_TYPESCRIPT)):
                shop = self.shops[language] = DomainOnGraph(formats=formats, other_code=code)
                shop.edited("ordering/order/order-factory", "unlink", "creates", "ordering/order/order")
                unlinked = (shop.texts(), shop.held == shop.read_afresh)
                shop.edited("ordering/order/order-factory", "link", "creates", "ordering/order/order")
                self.written[language] = (*unlinked, shop.texts(), shop.held == shop.read_afresh)

        with after.all:
            for shop in self.shops.values():
                shop.removed()

        with it("should have its create operation answer nothing, in its language, on its card and on the graph"):
            changed = {"python": (CODE, " -> Order:", " -> None:"), "typescript": (_ORDER_TS, "): Order {", "): void {")}
            for language, (file, root, nothing) in changed.items():
                texts, is_as_read, _linked, _is_as_read = self.written[language]
                expect((texts[DOCUMENT], texts[file], is_as_read)).to(equal((
                    BOOKSHOP.replace("+ create(title: Title): Order\n", "+ create(title: Title): void\n"), self.code[language].replace(root, nothing), True)))

        with it("should have that operation answer the root again once linked, every line as it was"):
            for language, file in (("python", CODE), ("typescript", _ORDER_TS)):
                _unlinked, _is_as_read, texts, is_as_read = self.written[language]
                expect((texts[DOCUMENT], texts[file], is_as_read)).to(equal((BOOKSHOP, self.code[language], True)))

    with context("that would create more than one root, or none it may"):
        with before.all:
            self.shop = DomainOnGraph()

        with after.all:
            self.shop.removed()

        with it("should refuse a second root to create, writing no line"):
            expect(refusal_of(self.shop, "ordering/order/order-factory", "link", "creates", "ordering/basket/basket")).to(contain("creates leads to [Order](#ordering/order/order) already"))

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

    with context("in an aggregate whose classes code declares"):
        with context("with a factory added"):
            with before.all:
                self.edited = EditedShop("ordering/order", "new_factory", "GiftFactory", code=ORDER_PY, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should declare its class after the aggregate's classes, marked a factory, its create answering the root"):
                expect(self.edited.shop.code).to(equal(ORDER_PY + _GIFT_FACTORY_PY))

            with it("should write its card in the domain model"):
                expect(self.edited.shop.text).to(contain("#### GiftFactory <<Factory>>\n\n------\n----\n+ create(): Order\n"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with a factory its code declares renamed"):
            with before.all:
                self.edited = EditedShop("ordering/order/order-factory", "rename", "OrderMaker", code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should rename its class and its card"):
                expect((self.edited.shop.code, "#### OrderMaker <<Factory>>\n" in self.edited.shop.text)).to(equal((_ORDER_PY_WITH_FACTORY.replace("class OrderFactory:", "class OrderMaker:"), True)))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with the root a factory its code declares creates set to another"):
            with before.all:
                self.edited = EditedShop("ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/basket/basket", code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should have its class's create answer that root, and its card's"):
                written = ("def create(self, title: Title) -> Basket:" in self.edited.shop.code, "+ create(title: Title): Basket\n" in self.edited.shop.text)
                expect(written).to(equal((True, True)))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with a factory its code declares removed"):
            with before.all:
                self.edited = EditedShop("ordering/order/order-factory", "remove", code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should take its class out of the code with its decorator, leaving the code as it was before the factory"):
                expect(self.edited.shop.code).to(equal(ORDER_PY))

            with it("should take its card out of the domain model"):
                expect(self.edited.shop.text).not_to(contain("OrderFactory"))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with a factory its code declares moved under another aggregate code declares"):
            with before.all:
                self.edited = EditedShop("ordering/order/order-factory", "move_under", "ordering/basket", code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES, basket_code=BASKET_PY)

            with after.all:
                self.edited.shop.removed()

            with it("should take its class out of the code of the aggregate it left, its decorator with it"):
                expect(self.edited.shop.code).to(equal(ORDER_PY))

            with it("should declare its class in the code of the aggregate it joined, naming that aggregate and importing the root it creates"):
                expect((self.edited.shop.root / BASKET_CODE).read_text(encoding="utf-8")).to(equal(_BASKET_PY_WITH_FACTORY))

            with it("should keep no failed write of the code in the change log"):
                expect(self.edited.shop.practice.reading.graph.changes.failure_of("python")).to(equal(""))

            with it("should write its card in the aggregate it joined"):
                expect(self.edited.shop.text.partition("### Basket\n")[2].partition("## Catalogue")[0]).to(contain("#### OrderFactory <<Factory>>\n"))

            with it("should leave the knowledge graph holding what a read of every file gives"):
                expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

            with it("should answer within the target of one node edit"):
                expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with context("with a factory whose code makes the root it creates"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY.replace("title: Title) -> Order:\n        raise NotImplementedError", "title: Title) -> Order:\n        return Order(title)"), formats=BOTH_FILES, basket_code=BASKET_PY)
                self.before = self.shop.texts()
                self.refusal = refusal_of(self.shop, "ordering/order/order-factory", "relink", "creates", "ordering/order/order", "ordering/basket/basket")

            with after.all:
                self.shop.removed()

            with it("should refuse another root in its place, naming the line"):
                expect(self.refusal).to(contain(f"{CODE} line 29: return Order(title)"))

            with it("should leave the domain model and the code as they were"):
                expect(self.shop.texts()).to(equal(self.before))

        with context("with a factory that other code makes"):
            with before.all:
                self.shop = DomainOnGraph(code=f"{_ORDER_PY_WITH_FACTORY}\n\nORDERS = OrderFactory()\n", formats=BOTH_FILES)
                self.before = self.shop.texts()
                self.refusal = refusal_of(self.shop, "ordering/order/order-factory", "remove")

            with after.all:
                self.shop.removed()

            with it("should refuse its removal, naming the file"):
                expect(self.refusal).to(contain(f"{CODE} still reads its class OrderFactory"))

            with it("should leave the domain model and the code as they were"):
                expect(self.shop.texts()).to(equal(self.before))

        with context("with a factory renamed while other code that names it cannot be written"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES, basket_code=BASKET_PY.replace("annotations\n", "annotations\n\nfrom ordering.order.order import OrderFactory\n", 1))
                self.before, self.ids = self.shop.texts(), self.shop.ids
                self.failure = self.shop.failure_writing(BASKET_CODE, "ordering/order/order-factory", "rename", "OrderMaker")
                self.held, self.as_read = (self.shop.held, self.shop.ids), (self.shop.read_afresh, self.ids)

            with after.all:
                self.shop.removed()

            with it("should leave the domain model, the code that declares it and the code that names it as they were"):
                expect((type(self.failure).__name__, self.shop.texts())).to(equal(("EditNotSaved", self.before)))

            with it("should leave the knowledge graph holding what a read of every file gives, under the identities it had"):
                expect(self.held).to(equal(self.as_read))

        with context("with a factory renamed while the domain model cannot be written"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES)
                self.before = self.shop.texts()
                self.failure = self.shop.failure_writing(DOCUMENT, "ordering/order/order-factory", "rename", "OrderMaker")

            with after.all:
                self.shop.removed()

            with it("should leave the domain model and the code as they were"):
                expect((type(self.failure).__name__, self.shop.texts())).to(equal(("EditNotSaved", self.before)))

        with context("with a factory its code declares moved under an aggregate no code declares"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES)
                self.refusal = refusal_of(self.shop, "ordering/order/order-factory", "move_under", "ordering/basket")

            with after.all:
                self.shop.removed()

            with it("should refuse it, its class having no file to go to"):
                expect(self.refusal).to(contain(CODE, "no code declares a class of ordering/basket"))

            with it("should leave its card and its class as they were"):
                expect((self.shop.text, self.shop.code)).to(equal((BOOKSHOP, _ORDER_PY_WITH_FACTORY)))

        with context("with a factory added below a comment on its last class and above a decorated function"):
            with before.all:
                self.edited = EditedShop("ordering/order", "new_factory", "GiftFactory", code=f"{ORDER_PY}    # {_COMMENT}\n# {_COMMENT}\n{_DECORATED}", formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should declare it between them, the comment under its class and the decorator over its function"):
                expect(self.edited.shop.code).to(equal(f"{ORDER_PY}    # {_COMMENT}\n# {_COMMENT}\n{_GIFT_FACTORY_PY}{_DECORATED}"))

        with context("with a factory added that its code cannot be written with"):
            with before.all:
                self.shop = DomainOnGraph(code=ORDER_PY, formats=BOTH_FILES)
                self.before = self.shop.texts()
                self.failure = self.shop.failure_writing(CODE, "ordering/order", "new_factory", "GiftFactory")

            with after.all:
                self.shop.removed()

            with it("should leave the domain model as it was"):
                expect((type(self.failure).__name__, self.shop.texts())).to(equal(("EditNotSaved", self.before)))

            with it("should leave the knowledge graph holding what a read of both files gives"):
                expect(self.shop.held).to(equal(self.shop.read_afresh))

        with context("with a factory its code declares moved to an aggregate whose code cannot be written"):
            with before.all:
                self.shop = DomainOnGraph(code=_ORDER_PY_WITH_FACTORY, formats=BOTH_FILES, basket_code=BASKET_PY)
                self.before = self.shop.texts()
                self.failure = self.shop.failure_writing(BASKET_CODE, "ordering/order/order-factory", "move_under", "ordering/basket")

            with after.all:
                self.shop.removed()

            with it("should leave the domain model and the code of both aggregates as they were"):
                expect((type(self.failure).__name__, self.shop.texts())).to(equal(("EditNotSaved", self.before)))

            with it("should leave the knowledge graph holding what a read of every file gives"):
                expect(self.shop.held).to(equal(self.shop.read_afresh))

        with context("with a factory added to a code file that declares none of its classes"):
            with it("should refuse it, naming the file and the aggregate"):
                shop = DomainOnGraph(code=ORDER_PY, formats=BOTH_FILES, basket_code=BASKET_PY)
                expect(lambda: BlockInCode(shop.node("ordering/order"), BASKET_CODE).checked()).to(raise_error(AggregateRuleBroken, contain(BASKET_CODE, "ordering/order")))
                shop.removed()

        with context("with a factory renamed whose name another class of its file shares"):
            with before.all:
                self.edited = EditedShop("ordering/order/order-factory", "rename", "OrderMaker", code=f"{_ORDER_PY_WITH_FACTORY}\n\nclass OrderFactory:\n    pass\n", formats=BOTH_FILES)

            with after.all:
                self.edited.shop.removed()

            with it("should have the classes beside it name the other class as they did"):
                expect(self.edited.shop.node("ordering/order/order").get_fact("peer_names")).to(equal(["Order", "OrderLine", "OrderMaker", "OrderFactory"]))
