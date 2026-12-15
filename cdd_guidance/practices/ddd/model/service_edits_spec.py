"""The domain services of an aggregate, added, renamed, moved, removed and given the aggregates they work on by DDD's node
tools on the bookshop, where the domain model alone writes the service and where code declares its class. A service names
the aggregates it works on and has no home on one object (``service-is-homeless``). Each edit is made once for its
context, so each example only reads what it wrote."""

from expects import be_below, be_empty, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, BOTH_FILES, CODE, DOCUMENT, ORDER_PY, DomainOnGraph, DomainOpenedByNames, EditedShop, refusal_of
from harness.guidance.node_tools import PracticeNodeTools

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_SERVICE, _ORDER, _BASKET = "ordering/order/checkout", "ordering/order", "ordering/basket"
# A service's card, as the domain model writes it.
_CARD = "#### {name} <<Domain Service>>\n\n------\n----\n+ {operation}: void\n"
# Seed: the class of Checkout below the classes of Order's code, as tactics writes it.
_CHECKOUT_PY = '''

@domain_service
class Checkout:
    """Module: Ordering | custom · Order"""

    def checkOut(self, order: Order) -> None:
        raise NotImplementedError
'''
_ORDER_PY_WITH_SERVICE = ORDER_PY + _CHECKOUT_PY
# The same, whose operation a person wrote: it uses the order it is handed.
_ORDER_PY_USING = _ORDER_PY_WITH_SERVICE.removesuffix("        raise NotImplementedError\n") + "        order.place()\n"
# The same, with what a person added to the class: a constructor, a helper and an operation that only tells something.
_WRITTEN_MORE = '''    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    def _ready(self) -> bool:
        return True

    def describe(self) -> str:
        return "the order goes to the till"  # for the order's page

'''
_ORDER_PY_WRITTEN_MORE = _ORDER_PY_WITH_SERVICE.replace("    def checkOut(", f"{_WRITTEN_MORE}    def checkOut(", 1)
# Seed: Basket's code names the service, and calls it.
_BASKET_PY_CALLING = BASKET_PY.replace("annotations\n", "annotations\n\nfrom ordering.order.order import Checkout\n", 1).replace(
    "    def empty(self)", "    def pay(self, till: Checkout, order: Order) -> None:\n        till.checkOut(order)\n\n    def empty(self)"
)
# The class aggregate.new_domain_service declares for Pricing after the classes of Order's code.
_PRICING_PY = '''

@domain_service
class Pricing:
    """Module: Ordering | custom · Order"""

    def pricing(self, order: Order, basket: Basket) -> None:
        raise NotImplementedError
'''
# The import Order's code gets for a type of Basket's.
_IMPORTING_BASKET = "annotations\n\nfrom ordering.basket.basket import Basket\n"
# The domain model where the event map has the service react to the event, and Basket's card takes the service.
_BOOKSHOP_REACTING = BOOKSHOP.replace("consumed by [Basket](#basket)", "consumed by [Basket](#basket), Checkout").replace("+ empty(): void", "+ empty(): void\n+ pay(till: Checkout): void")
# Order's and Basket's code in TypeScript.
_ORDER_TS, _BASKET_TS = "ordering/order/order.ts", "ordering/basket/basket.ts"
_IN_TYPESCRIPT = {"model": ["markdown"], "tactics": ["typescript"]}
_ORDER_TS_WITH_SERVICE = """/** Module: Ordering | custom · Order */
@AggregateRoot()
@Entity()
export class Order {
  orderId: OrderId;
}

/** Module: Ordering | custom · Order */
@DomainService()
export class Checkout {
  checkOut(order: Order): void {
    throw new Error('not implemented');
  }
}
"""
_ORDER_TS_USING = _ORDER_TS_WITH_SERVICE.replace("    throw new Error('not implemented');\n", "    order.place(); // the order\n")
_BASKET_TS_CODE = """/** Module: Ordering | custom · Basket */
@AggregateRoot()
@Entity()
export class Basket {
  bookIds: BookId[];
}
"""
_IMPORTING_BASKET_TS = "import type { Basket } from '../basket/basket';\n\n"
# What the operation of Checkout takes in TypeScript that its card does not show, each used by its body, with what the
# operation takes once Basket is handed to it too.
_UNSHOWN_TS = {
    "{ code, loud }: Till": "order: Order, { code, loud }: Till, basket: Basket",
    "{ code = 'x' }: { code?: string } = {}": "order: Order, basket: Basket, { code = 'x' }: { code?: string } = {}",
    "...codes: string[]": "order: Order, basket: Basket, ...codes: string[]",
}
# Checkout's operation declared in TypeScript in a way no edit of it can write, with what a link leaves in its place.
_UNREAD_TS = {
    "an arrow function": "  checkOut = (order: Order): void => {\n    throw new Error('not implemented');\n  };\n",
    "an arrow function with a type": "  readonly checkOut: (order: Order) => void = (order) => {\n    throw new Error('not implemented');\n  };\n",
    "one beside another": "  quote(order: Order): void {}\n  pay = async (order: Order): Promise<void> => {\n    throw new Error('not implemented');\n  };\n",
}
# What the operation of Checkout may take, besides or in place of the order alone.
_TAKING = {"both": "order: Order, basket: Basket", "a caller's choice": "order: Order, *, loud: bool = False", "another basket": "order: Order, basket: list[str]"}
# Each edit of a service but its add, made on a bookshop of its own.
_EDITS = {
    "renamed": (_SERVICE, "rename", "TillCheckout"),
    "removed": (_SERVICE, "remove"),
    "linked": (_SERVICE, "link", "worksOn", _BASKET),
    "unlinked": (_SERVICE, "unlink", "worksOn", _ORDER),
    "relinked": (_SERVICE, "relink", "worksOn", _ORDER, _BASKET),
    "moved": (_SERVICE, "move_under", _BASKET),
}
_ADDED = (_ORDER, "new_domain_service", "Pricing", [_ORDER, _BASKET])


def _is_as_read(shop: DomainOnGraph) -> bool:
    """Whether the graph holds what a read of every file gives, each node by its id."""
    return (shop.held, shop.ids) == (shop.read_afresh, shop.ids_read_afresh)


def _taking(operation: str) -> DomainOnGraph:
    """The bookshop whose Checkout takes what _TAKING says of operation, on its card and in its code."""
    taken = _TAKING[operation]
    return DomainOnGraph(code=_ORDER_PY_WITH_SERVICE.replace("order: Order)", f"{taken})"), text=BOOKSHOP.replace("checkOut(order: Order)", f"checkOut({taken})"), formats=BOTH_FILES, basket_code=BASKET_PY)


def _by_card(shop: DomainOnGraph) -> DomainClass:
    """Checkout as a tool names it by its card, once its file is read, as each call of a tool reads it first."""
    return DomainClass.from_graph_node(shop.tools_of(_SERVICE)._graph_node, shop.practice, DOCUMENT)


def _card(shop: DomainOnGraph, name: str) -> str:
    """The card of the service called name as the domain model writes it, up to the next heading."""
    return f"#### {name} <<Domain Service>>" + shop.text.partition(f"#### {name} <<Domain Service>>")[2].partition("\n#")[0].partition("\nIntegrations:")[0].rstrip() + "\n"


def _shop_in_typescript(order: str) -> DomainOnGraph:
    """The bookshop whose Order and Basket are declared in TypeScript, as order writes Order's."""
    return DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: order, _BASKET_TS: _BASKET_TS_CODE})


def _text_of(shop: DomainOnGraph, file: str) -> str:
    return (shop.root / file).read_text(encoding="utf-8")


with description("the domain services of an aggregate") as self:
    with context("that the domain model alone writes"):
        with before.all:
            self.added = EditedShop(*_ADDED)
            self.edited = {said: EditedShop(*edit) for said, edit in _EDITS.items()}
            self.shops = [self.added.shop, *(each.shop for each in self.edited.values())]
            self.unlike_a_read = [shop.text for shop in self.shops if not _is_as_read(shop)]
            self.slowest = max(each.took for each in (self.added, *self.edited.values()))

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should hand the operation of one added the root of each aggregate it works on"):
            expect(_card(self.added.shop, "Pricing")).to(equal(_CARD.format(name="Pricing", operation="pricing(order: Order, basket: Basket)")))

        with it("should be added by a tool of the tactics fidelity, not of the model"):
            tools = PracticeNodeTools(self.added.shop.practice)
            expect(("aggregate.new_domain_service" in tools.of_fidelity("tactics"), "aggregate.new_domain_service" in tools.of_fidelity("model"))).to(equal((True, False)))

        with it("should head the card of one renamed by its new name"):
            expect(_card(self.edited["renamed"].shop, "TillCheckout")).to(equal(_CARD.format(name="TillCheckout", operation="checkOut(order: Order)")))

        with it("should take the card of one removed out of the domain model"):
            expect(self.edited["removed"].shop.text).not_to(contain("Checkout"))

        with it("should hand the operation of one linked to another aggregate that one's root too"):
            expect(_card(self.edited["linked"].shop, "Checkout")).to(equal(_CARD.format(name="Checkout", operation="checkOut(order: Order, basket: Basket)")))

        with it("should hand the operation of one unlinked from an aggregate its root no more"):
            expect(_card(self.edited["unlinked"].shop, "Checkout")).to(equal(_CARD.format(name="Checkout", operation="checkOut()")))

        with it("should hand the operation of one relinked the root of the aggregate in place of the other's"):
            expect(_card(self.edited["relinked"].shop, "Checkout")).to(equal(_CARD.format(name="Checkout", operation="checkOut(basket: Basket)")))

        with it("should write the card of one moved in the aggregate it joined"):
            expect(self.edited["moved"].shop.text.partition("### Basket\n")[2].partition("## Catalogue")[0]).to(contain("#### Checkout <<Domain Service>>\n"))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.unlike_a_read).to(be_empty)

        with it("should answer within the target of one node edit"):
            expect(self.slowest).to(be_below(_EDIT_TARGET_S))

    with context("that the event map and another card name"):
        with before.all:
            self.renamed, self.removed = (DomainOnGraph(text=_BOOKSHOP_REACTING) for _each in range(2))
            self.renamed.edited(*_EDITS["renamed"])
            self.told = self.removed.edited(*_EDITS["removed"]).told_with_answer
            self.are_as_read = [_is_as_read(shop) for shop in (self.renamed, self.removed)]

        with after.all:
            for shop in (self.renamed, self.removed):
                shop.removed()

        with it("should be called by its new name in each, once renamed"):
            expect(self.renamed.text).to(equal(_BOOKSHOP_REACTING.replace("Checkout", "TillCheckout")))

        with it("should be out of the event map, once removed"):
            expect(self.removed.text).to(contain("- OrderPlaced: emitted by [Order](#order); consumed by [Basket](#basket)\n"))

        with it("should answer the event it reacted to and the member that still names it, once removed"):
            expect(self.told).to(equal({"reactions_taken_out": ["ordering/order/order-placed"], "names_left_alone": ["ordering/basket/basket: + pay(till: Checkout): void"]}))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.are_as_read).to(equal([True, True]))

    with context("that would work on what no service may"):
        with before.all:
            self.shop = DomainOnGraph()

        with after.all:
            self.shop.removed()

        with it("should refuse an entity, writing no line"):
            expect(refusal_of(self.shop, _SERVICE, "link", "worksOn", "ordering/order/payment")).to(contain("ordering/order/payment is a Entity"))

        with it("should refuse an aggregate that states no root, writing no line"):
            expect(refusal_of(self.shop, _SERVICE, "link", "worksOn", "catalogue/shelf")).to(contain("catalogue/shelf states no root yet"))

    with context("that code declares"):
        with before.all:
            self.added = EditedShop(*_ADDED, code=ORDER_PY, formats=BOTH_FILES, basket_code=BASKET_PY)
            self.edited = {said: EditedShop(*edit, code=_ORDER_PY_WITH_SERVICE, formats=BOTH_FILES, basket_code=BASKET_PY) for said, edit in _EDITS.items()}
            self.shops = [self.added.shop, *(each.shop for each in self.edited.values())]
            self.unlike_a_read = [shop.text for shop in self.shops if not _is_as_read(shop)]
            self.failed = [said for shop in self.shops if (said := shop.practice.reading.graph.changes.failure_of("python"))]
            self.slowest = max(each.took for each in (self.added, *self.edited.values()))

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should declare the class of one added after the aggregate's classes, the root of another aggregate imported"):
            expect(self.added.shop.code).to(equal(ORDER_PY.replace("annotations\n", _IMPORTING_BASKET, 1) + _PRICING_PY))

        with it("should call the class of one renamed by its new name"):
            expect(self.edited["renamed"].shop.code).to(equal(_ORDER_PY_WITH_SERVICE.replace("class Checkout:", "class TillCheckout:")))

        with it("should take the class of one removed out of the code with its decorator"):
            expect(self.edited["removed"].shop.code).to(equal(ORDER_PY))

        with it("should have the class of one linked to another aggregate take its root too, imported"):
            expect(self.edited["linked"].shop.code).to(equal(_ORDER_PY_WITH_SERVICE.replace("annotations\n", _IMPORTING_BASKET, 1).replace("order: Order)", "order: Order, basket: Basket)")))

        with it("should have the class of one unlinked from an aggregate take its root no more"):
            expect(self.edited["unlinked"].shop.code).to(equal(_ORDER_PY_WITH_SERVICE.replace(", order: Order)", ")")))

        with it("should have the class of one relinked take the root in place of the other, imported"):
            expect(self.edited["relinked"].shop.code).to(equal(_ORDER_PY_WITH_SERVICE.replace("annotations\n", _IMPORTING_BASKET, 1).replace("order: Order)", "basket: Basket)")))

        with it("should declare the class of one moved in the code of the aggregate it joined, importing the root it works on"):
            moved = (BASKET_PY + _CHECKOUT_PY.replace("custom · Order", "custom · Basket")).replace("annotations\n", "annotations\n\nfrom ordering.order.order import Order\n", 1)
            expect((self.edited["moved"].shop.code, _text_of(self.edited["moved"].shop, BASKET_CODE))).to(equal((ORDER_PY, moved)))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

        with it("should keep no failed write of the code in the change log"):
            expect(self.failed).to(be_empty)

        with it("should answer within the target of one node edit"):
            expect(self.slowest).to(be_below(_EDIT_TARGET_S))

    with context("with a file that cannot be written"):
        with before.all:
            self.unlike_before, self.unlike_a_read = [], []
            for said, edit in (("added", _ADDED), *_EDITS.items()):
                for file in (CODE, DOCUMENT):
                    shop = DomainOnGraph(code=_ORDER_PY_WITH_SERVICE, formats=BOTH_FILES, basket_code=BASKET_PY)
                    texts = shop.texts()
                    if shop.failure_writing(file, *edit) is None or shop.texts() != texts:
                        self.unlike_before.append((said, file))
                    if not _is_as_read(shop):
                        self.unlike_a_read.append((said, file))
                    shop.removed()

        with it("should leave the domain model and the code as they were, whichever edit and file it is"):
            expect(self.unlike_before).to(be_empty)

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("whose code uses the aggregate it is handed"):
        with before.all:
            self.shop = DomainOnGraph(code=_ORDER_PY_USING, formats=BOTH_FILES, basket_code=BASKET_PY)
            self.before = self.shop.texts()
            self.refused = [refusal_of(self.shop, *_EDITS[said]) for said in ("unlinked", "relinked")]
            self.after = self.shop.texts()
            self.shop.edited(*_EDITS["linked"])
            self.answering = DomainOnGraph(code=_ORDER_PY_WITH_SERVICE.replace("order: Order) -> None", "order: Order) -> Order"), formats=BOTH_FILES, basket_code=BASKET_PY)
            self.refused_answering = refusal_of(self.answering, *_EDITS["unlinked"])

        with after.all:
            for shop in (self.shop, self.answering):
                shop.removed()

        with it("should refuse taking it off, or another in its place, naming the line"):
            expect([f"{CODE} line 29: order.place()" in each for each in self.refused]).to(equal([True, True]))

        with it("should leave every file as it was when refused"):
            expect(self.after).to(equal(self.before))

        with it("should refuse taking it off where its operation answers the aggregate's root, naming the line"):
            expect(self.refused_answering).to(contain(f"{CODE} line 28: def checkOut(self, order: Order) -> Order:"))

        with it("should take another aggregate too, its body as it was"):
            expect(self.shop.code).to(contain("    def checkOut(self, order: Order, basket: Basket) -> None:\n        order.place()\n"))

    with context("whose class a person wrote more in"):
        with before.all:
            self.shops = {said: DomainOnGraph(code=_ORDER_PY_WRITTEN_MORE, formats=BOTH_FILES, basket_code=BASKET_PY) for said in ("linked", "relinked")}
            for said, shop in self.shops.items():
                shop.edited(*_EDITS[said])
            self.are_as_read = [_is_as_read(shop) for shop in self.shops.values()]
            self.properties = [shop.node(_SERVICE).get_fact("property_names") or [] for shop in self.shops.values()]

        with after.all:
            for shop in self.shops.values():
                shop.removed()

        with it("should have the operation that works on the aggregates take another, every other line as it was"):
            expect(self.shops["linked"].code).to(equal(_ORDER_PY_WRITTEN_MORE.replace("annotations\n", _IMPORTING_BASKET, 1).replace("order: Order)", "order: Order, basket: Basket)")))

        with it("should have that operation take one in place of another, every other line as it was"):
            expect(self.shops["relinked"].code).to(equal(_ORDER_PY_WRITTEN_MORE.replace("annotations\n", _IMPORTING_BASKET, 1).replace("order: Order)", "basket: Basket)")))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.are_as_read).to(equal([True, True]))

        with it("should count no field its constructor sets among the properties it declares, as a read counts none"):
            expect(self.properties).to(equal([[], []]))

    with context("that the code of another aggregate names"):
        with before.all:
            self.shops = {said: DomainOnGraph(code=_ORDER_PY_WITH_SERVICE, formats=BOTH_FILES, basket_code=_BASKET_PY_CALLING) for said in ("linked", "unlinked", "renamed", "removed")}
            self.told = [self.shops[said].edited(*_EDITS[said]).told_with_answer for said in ("linked", "unlinked")]
            self.shops["renamed"].edited(*_EDITS["renamed"])
            self.refusal = refusal_of(self.shops["removed"], *_EDITS["removed"])
            self.unlike_a_read = [said for said, shop in self.shops.items() if not _is_as_read(shop)]

        with after.all:
            for shop in self.shops.values():
                shop.removed()

        with it("should answer the line that calls it with what it took, once it takes something else"):
            expect(self.told).to(equal([{"code_left_alone": [f"{BASKET_CODE} line 16: till.checkOut(order)"]}] * 2))

        with it("should be called by its new name there, once renamed"):
            expect(_text_of(self.shops["renamed"], BASKET_CODE)).to(equal(_BASKET_PY_CALLING.replace("Checkout", "TillCheckout")))

        with it("should refuse its removal, naming the file that reads its class"):
            expect(self.refusal).to(contain(f"{BASKET_CODE} still reads its class Checkout"))

        with it("should leave its class in the code when its removal is refused"):
            expect(self.shops["removed"].code).to(equal(_ORDER_PY_WITH_SERVICE))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("that code in a language with braces declares"):
        with before.all:
            self.shops = {said: _shop_in_typescript(_ORDER_TS_WITH_SERVICE) for said in ("renamed", "removed", "linked", "unlinked", "relinked")}
            for said, shop in self.shops.items():
                shop.edited(*_EDITS[said])
            self.unlike_a_read = [said for said, shop in self.shops.items() if not _is_as_read(shop)]
            self.using = _shop_in_typescript(_ORDER_TS_USING)
            self.refusal = refusal_of(self.using, *_EDITS["unlinked"])
            self.still = _shop_in_typescript(_ORDER_TS_WITH_SERVICE)
            before = self.still.texts()
            self.move_refused = refusal_of(self.still, *_EDITS["moved"])
            self.is_as_it_was = self.still.texts() == before

        with after.all:
            for shop in (*self.shops.values(), self.using, self.still):
                shop.removed()

        with it("should write each edit of it on the lines of its class"):
            expect({said: _text_of(shop, _ORDER_TS) for said, shop in self.shops.items()}).to(equal({
                "renamed": _ORDER_TS_WITH_SERVICE.replace("class Checkout", "class TillCheckout"),
                "removed": _ORDER_TS_WITH_SERVICE.partition("\n/** Module: Ordering | custom · Order */\n@DomainService()")[0],
                "linked": _IMPORTING_BASKET_TS + _ORDER_TS_WITH_SERVICE.replace("order: Order)", "order: Order, basket: Basket)"),
                "unlinked": _ORDER_TS_WITH_SERVICE.replace("order: Order)", ")"),
                "relinked": _IMPORTING_BASKET_TS + _ORDER_TS_WITH_SERVICE.replace("order: Order)", "basket: Basket)"),
            }))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

        with it("should refuse taking off an aggregate its code uses, naming the line"):
            expect(self.refusal).to(contain(f"{_ORDER_TS} line 12: order.place(); // the order"))

        with it("should leave its code as it was when refused"):
            expect(_text_of(self.using, _ORDER_TS)).to(equal(_ORDER_TS_USING))

        with it("should refuse moving it to another aggregate, saying why and what to do, writing no line"):
            said = [each in self.move_refused for each in (f"{_ORDER_TS} is written in typescript", f"Move its code to {_BASKET_TS} and its card by hand")]
            expect((*said, self.is_as_it_was)).to(equal((True, True, True)))

    with context("whose operation its code declares in a way no edit can write"):
        with before.all:
            self.changed, self.told, self.unlike_a_read = [], {}, []
            written = "  checkOut(order: Order): void {\n    throw new Error('not implemented');\n  }\n"
            for said, unread in _UNREAD_TS.items():
                code = _ORDER_TS_WITH_SERVICE.replace(written, unread)
                for kind in (DomainOnGraph, DomainOpenedByNames):
                    shop = kind(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: code, _BASKET_TS: _BASKET_TS_CODE}, text=BOOKSHOP.replace("checkOut(", "pay(") if said == "one beside another" else BOOKSHOP)
                    # By its card, as a chat names it, so its code is one of the other formats the edit is written in.
                    self.told[said, kind.__name__] = _by_card(shop).link("worksOn", _BASKET).told_with_answer["code_left_alone"]
                    if _text_of(shop, _ORDER_TS) != code:
                        self.changed.append(_text_of(shop, _ORDER_TS))
                    if not _is_as_read(shop.opened() if isinstance(shop, DomainOpenedByNames) else shop):
                        self.unlike_a_read.append((said, kind.__name__))
                    shop.removed()

        with it("should leave the code as it was, with no second operation beside it"):
            expect(self.changed).to(be_empty)

        with it("should answer the line that declares it, for a person to change"):
            left = "stays as it was, since it is not declared as a method an edit can write; change it there as its card now says"
            expect(self.told).to(equal({(said, kind): [f"{_ORDER_TS} line {'12: pay' if said == 'one beside another' else '11: checkOut'} {left}"] for said, kind in self.told}))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("whose operation takes what its card does not show"):
        with before.all:
            self.linked, self.unlinked, self.told, self.unlike_a_read = {}, {}, [], []
            for unshown in _UNSHOWN_TS:
                code = _ORDER_TS_WITH_SERVICE.replace("order: Order)", f"order: Order, {unshown})")
                for kind in (DomainOnGraph, DomainOpenedByNames):
                    for said, taken in (("linked", self.linked), ("unlinked", self.unlinked)):
                        shop = kind(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: code, _BASKET_TS: _BASKET_TS_CODE})
                        self.told.append(shop.edited(*_EDITS[said]).told_with_answer["code_left_alone"][0].partition(": ")[2])
                        taken[unshown, kind.__name__] = _text_of(shop, _ORDER_TS).partition("  checkOut(")[2].partition("): void")[0]
                        if not _is_as_read(shop.opened() if isinstance(shop, DomainOpenedByNames) else shop):
                            self.unlike_a_read.append((said, unshown, kind.__name__))
                        shop.removed()

        with it("should keep it where a caller gives it, once the service works on one more aggregate"):
            expect(self.linked).to(equal({(unshown, kind): _UNSHOWN_TS[unshown] for unshown, kind in self.linked}))

        with it("should keep it alone, once the service works on no aggregate"):
            expect(self.unlinked).to(equal({(unshown, kind): unshown for unshown, kind in self.unlinked}))

        with it("should answer the line that takes it"):
            expect(self.told).to(equal([f"checkOut keeps `{unshown}`, which its card does not show" for unshown in _UNSHOWN_TS for _each in range(4)]))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("whose operation names a type of its own"):
        with before.all:
            code = _ORDER_TS_WITH_SERVICE.replace("checkOut(order: Order)", "checkOut<T extends Order>(order: T)")
            self.shop = DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: code, _BASKET_TS: _BASKET_TS_CODE})
            self.shop.edited(*_EDITS["linked"])

        with after.all:
            self.shop.removed()

        with it("should keep that type, once the service works on one more aggregate"):
            expect(_text_of(self.shop, _ORDER_TS)).to(contain("  checkOut<T extends Order>(order: T, basket: Basket): void {\n"))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(_is_as_read(self.shop)).to(be_true)

    with context("whose operation takes more than the aggregates it works on"):
        with before.all:
            self.shops = {taken: _taking(taken) for taken in _TAKING}
            self.shops["both"].edited(*_EDITS["relinked"])
            self.shops["a caller's choice"].edited(*_EDITS["linked"])
            self.before = self.shops["another basket"].texts()
            self.refusal = refusal_of(self.shops["another basket"], *_EDITS["linked"])
            self.unlike_a_read = [taken for taken, shop in self.shops.items() if not _is_as_read(shop)]

        with after.all:
            for shop in self.shops.values():
                shop.removed()

        with it("should take a root once, relinked to an aggregate it works on already"):
            expect(self.shops["both"].code).to(contain("    def checkOut(self, basket: Basket) -> None:\n"))

        with it("should take another root before what a caller may leave out"):
            expect(self.shops["a caller's choice"].code).to(contain("    def checkOut(self, order: Order, basket: Basket, *, loud: bool = False) -> None:\n"))

        with it("should refuse a root called what it calls something else, writing no line"):
            expect(("takes a parameter called basket already, `basket: list[str]`" in self.refusal, self.shops["another basket"].texts())).to(equal((True, self.before)))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("with code the knowledge graph has not read yet"):
        with before.all:
            self.unlike_a_read = []
            for said, edit in (("added", _ADDED), *_EDITS.items()):
                unread, read = (kind(code=_ORDER_PY_WITH_SERVICE, formats=BOTH_FILES, basket_code=BASKET_PY) for kind in (DomainOpenedByNames, DomainOnGraph))
                for shop in (unread, read):
                    shop.edited(*edit)
                if unread.texts() != read.texts():
                    self.unlike_a_read.append(said)
                for shop in (unread, read):
                    shop.removed()
            # The first lines of the service's TypeScript file after each edit, with the aggregate's file read and not read.
            self.imported = {}
            for said, edit in (("added", _ADDED), ("linked", _EDITS["linked"]), ("relinked", _EDITS["relinked"])):
                for kind in (DomainOnGraph, DomainOpenedByNames):
                    shop = kind(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_WITH_SERVICE, _BASKET_TS: _BASKET_TS_CODE})
                    shop.edited(*edit)
                    self.imported[said, kind.__name__] = _text_of(shop, _ORDER_TS)[: len(_IMPORTING_BASKET_TS)]
                    shop.removed()

        with it("should write what it writes with every file read, whichever edit it is"):
            expect(self.unlike_a_read).to(be_empty)

        with it("should import the root of another aggregate in TypeScript too"):
            expect(self.imported).to(equal(dict.fromkeys(self.imported, _IMPORTING_BASKET_TS)))

    with context("given a type no file gives its code"):
        with before.all:
            hidden = _BASKET_TS_CODE.replace("export class", "class")
            self.shops = [DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_WITH_SERVICE, _BASKET_TS: basket}) for basket in (hidden, hidden, _BASKET_TS_CODE)]
            self.linked = self.shops[0].edited(*_EDITS["linked"]).told_with_answer
            self.added = self.shops[1].edited(*_ADDED)._edited.told_with_answer
            edits = (("new_member", "+ last: Receipt"), ("edit_member", f"{_SERVICE}/last", "+ last: Receipt | Error"))
            self.members = [getattr(_by_card(self.shops[2]), tool)(*said).told_with_answer for tool, *said in edits]

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should answer the file, the line and the type to import, whichever edit gives it"):
            told = [{"imports_missing": [f"{_ORDER_TS} line {line}: nothing gives it {name}; import it there"]} for line, name in ((11, "Basket"), (21, "Basket"), (11, "Receipt"))]
            expect([self.linked, self.added, self.members[0]]).to(equal(told))

        with it("should answer none that its code had before the edit"):
            expect(self.members[1]).to(be_empty)
