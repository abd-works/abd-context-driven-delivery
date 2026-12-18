"""The domain events of an aggregate, added, renamed, removed, given another payload, told to other aggregates and
moved to another publisher by DDD's node tools on the bookshop, where the domain model alone writes the event and where
code declares its class. One aggregate publishes an event and its name is a fact in the past tense
(``domain-events-past-tense``). Each edit of code is made once for its context, so each example only reads what it
wrote."""

from expects import be_below, be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, BOTH_FILES, CODE, CONTEXT_FILES, DOCUMENT, ORDER_PY, DomainOnGraph, DomainOpenedByNames, EditedShop, refusal_of

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_EVENT = "ordering/order/order-placed"
# Seed: the class of OrderPlaced below the classes of Order's code, as tactics writes it.
_PLACED_PY = '''

@domain_event
class OrderPlaced:
    """Module: Ordering | custom · Order"""

    orderId: OrderId

    def __init__(self, orderId: OrderId) -> None:
        self.orderId = orderId
'''
_ORDER_PY_WITH_EVENT = ORDER_PY + _PLACED_PY
# Seed: Basket's code reads the event it reacts to from Order's.
_BASKET_PY_REACTING = BASKET_PY.replace("annotations\n", "annotations\n\nfrom ordering.order.order import OrderPlaced\n", 1).replace(
    "    def empty(self)", "    def clear_after(self, placed: OrderPlaced) -> None:\n        raise NotImplementedError\n\n    def empty(self)"
)
# The class aggregate.new_domain_event declares for OrderCancelled after the classes of Order's code.
_CANCELLED_PY = '''

@domain_event
class OrderCancelled:
    """Module: Ordering | custom · Order"""

    orderId: OrderId
    reason: Reason

    def __init__(self, orderId: OrderId, reason: Reason) -> None:
        self.orderId = orderId
        self.reason = reason
'''
# The code of Order importing the decorators of its classes, and the module that gives them.
_BLOCKS = "shared/blocks.py"
_ORDER_PY_IMPORTING = ORDER_PY.replace("annotations\n", "annotations\n\nfrom shared.blocks import aggregate_root, entity, value_object\n", 1)
# The event's class as a person wrote it: a constructor that does more than store the payload, and a method.
_WRITTEN_MORE = """        self._seen = set()

    def is_late(self) -> bool:
        return not self._seen
"""
# The same, of a constructor that works the field out, so no line of it only sets what it takes.
_WORKED_OUT = "        self.orderId = orderId.checked()\n"
_CANCELLED_PAYLOAD = ["orderId: OrderId", "reason: Reason"]
# The class model of Clearing, whose card takes the event by the name its code gives it.
_CLEARING = "ordering/order/.context/clearing-model.md"
_CLEARING_CARD = "# Clearing\n\n## Clearing\n\n------\n----\n+ clear(placed: OrderPlaced): void\n"
# Order's code in TypeScript, the constructor of its event declaring the payload.
_ORDER_TS = "ordering/order/order.ts"
_ORDER_TS_WITH_EVENT = """/** Module: Ordering | custom · Order */
@AggregateRoot()
@Entity()
export class Order {
  orderId: OrderId;
}

/** Module: Ordering | custom · Order */
@DomainEvent()
export class OrderPlaced {
  constructor(readonly orderId: OrderId) {}
}
"""
# The same, of a constructor a person wrote more in, and Basket's code, which reads the event or does not.
_IN_TYPESCRIPT = {"model": ["markdown"], "tactics": ["typescript"]}
_ORDER_TS_WRITTEN_MORE = _ORDER_TS_WITH_EVENT.replace("orderId: OrderId) {}", "orderId: OrderId) {\n    this.seen = new Set();\n  }")
_BASKET_TS = "ordering/basket/basket.ts"
_BASKET_TS_CODE = """/** Module: Ordering | custom · Basket */
@AggregateRoot()
@Entity()
export class Basket {
  bookIds: BookId[];
}
"""
_BASKET_TS_REACTING = 'import { OrderPlaced } from "../order/order";\n\n' + _BASKET_TS_CODE.replace("  bookIds: BookId[];\n", "  bookIds: BookId[];\n\n  clearAfter(placed: OrderPlaced): void {}\n")
# What the event's class holds of its own beside its payload: a private field, a constant and one it holds once for every
# event, in TypeScript and in Python, and a field no card names.
_OWN_TS = "  static readonly TYPE = 'order.placed';\n  readonly kind = 'placed';\n  private readonly seen = new Set<string>();\n\n"
_ORDER_TS_OWN = _ORDER_TS_WITH_EVENT.replace("  constructor(readonly orderId: OrderId) {}", _OWN_TS + "  constructor(readonly orderId: OrderId, private readonly clock: Clock) {}")
_ORDER_PY_OWN = _ORDER_PY_WITH_EVENT.replace('Order"""\n\n    orderId: OrderId\n\n    def __init__', 'Order"""\n\n    VERSION: ClassVar[int] = 1\n    orderId: OrderId\n    late: bool\n\n    def __init__')
# The event whose constructor takes one property a caller may leave out, on its card too, in TypeScript and as a data class.
_BOOKSHOP_AT = BOOKSHOP.replace("+ orderId: OrderId\n\nIntegrations:", "+ orderId: OrderId\n+ at: Date\n\nIntegrations:")
_ORDER_TS_AT = _ORDER_TS_WITH_EVENT.replace("constructor(readonly orderId: OrderId) {}", "constructor(readonly orderId: OrderId, readonly at?: Date) {\n    log(orderId);\n  }")
_ORDER_PY_AT = ORDER_PY + _PLACED_PY[: _PLACED_PY.index("    def __init__")].rstrip("\n").replace("@domain_event", "@domain_event\n@dataclass") + "\n    at: int = 0\n"
# Code that makes the event, in another folder.
_VAN = "shipping/van.py"
_VAN_PY = "from ordering.order.order import OrderPlaced\n\n\nclass Van:\n    def go(self) -> OrderPlaced:\n        return OrderPlaced(1)  # OrderPlaced(2) was the old one\n"
# The document's line for an event nobody reacts to.
_NOBODY_REACTS = "- OrderPlaced: emitted by [Order](#order)\n"
# An edit of each kind that writes the code of Order.
_CODE_EDITS = [
    ("ordering/order", "new_domain_event", "OrderCancelled", _CANCELLED_PAYLOAD),
    (_EVENT, "rename", "OrderSubmitted"),
    (_EVENT, "remove"),
    (_EVENT, "set_payload", ["total: Money"]),
    (_EVENT, "move_under", "ordering/basket"),
]
# Names that tell no fact, and facts whose verb is irregular or is not the last word.
_NO_FACTS = ("CancelOrder", "OrderCancellation", "SetPrice", "SeedOrder")
_FACTS = ("OrderPaid", "BookSold", "PriceSet", "CartCheckedOut", "OrderSentToPrinter")
# An edit of each kind, one after another, of events only the domain model writes.
_EDITS_IN_TURN = [
    ("catalogue/book", "new_domain_event", "BookRepriced"),
    (_EVENT, "set_payload", ["total: Money"]),
    (_EVENT, "link", "consumers", "catalogue/book"),
    (_EVENT, "rename", "OrderSubmitted"),
    ("ordering/order/order-submitted", "move_under", "ordering/basket"),
    ("ordering/basket/order-submitted", "remove"),
]


def _in_document(*edit: object) -> DomainOnGraph:
    """The bookshop no code declares, once edit, a node's path, a tool and its arguments, is made."""
    shop = DomainOnGraph()
    shop.edited(*edit)
    return shop


def _in_typescript(order: str, basket: str) -> DomainOnGraph:
    """The bookshop whose Order and Basket are declared in TypeScript, as order and basket write them."""
    return DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: order, _BASKET_TS: basket})


def _in_typescript_at() -> DomainOnGraph:
    """The bookshop whose event, in TypeScript, may be made without its `at`."""
    return DomainOnGraph(text=_BOOKSHOP_AT, formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_AT})


def _is_as_read(shop: DomainOnGraph) -> bool:
    """Whether the knowledge graph holds what a read of every file of shop gives."""
    return (shop.held, shop.ids) == (shop.read_afresh, shop.ids_read_afresh)


def _numbered(shop: DomainOnGraph, line: str) -> str:
    """line, one of Order's code as it is now, with its file and its number, as an answer names it."""
    return f"{CODE} line {[each.strip() for each in shop.code.splitlines()].index(line) + 1}: {line}"


def _aggregate(text: str, name: str) -> str:
    """What the document text writes of the aggregate called name."""
    return text.partition(f"\n### {name}\n")[2].partition("\n### ")[0].partition("\n## ")[0]


with description("the domain events of an aggregate"):
    with context("that only the domain model writes"):
        with before.all:
            self.added = _in_document("catalogue/book", "new_domain_event", "BookRepriced", ["bookId: BookId"])
            self.moved = _in_document(_EVENT, "move_under", "ordering/basket")
            self.consumed = _in_document(_EVENT, "link", "consumers", "catalogue/book")
            self.consumed.edited(_EVENT, "unlink", "consumers", "ordering/basket")
            self.unlinked = _in_document(_EVENT, "unlink", "consumers", "ordering/basket")

        with after.all:
            for shop in (self.added, self.moved, self.consumed, self.unlinked):
                shop.removed()

        with it("should be listed under the aggregate that publishes it and on a card of its payload once added"):
            book = _aggregate(self.added.text, "Book")
            expect(book).to(contain("#### BookRepriced <<Domain Event>>\n\n------\n+ bookId: BookId\n", "emits events:\n  - BookRepriced\n"))

        with it("should be emitted by that aggregate on the event map once added"):
            expect(self.added.text).to(contain("- BookRepriced: emitted by [Book](#book)"))

        with it("should be called by its new name wherever the document names it once renamed"):
            shop = DomainOnGraph(text=BOOKSHOP.replace("+ place(): OrderPlaced\n", "+ place(): OrderPlaced\n+ undo(placed: OrderPlaced): void\n"))
            before = shop.text
            shop.edited(_EVENT, "rename", "OrderSubmitted")
            expect(shop.text).to(equal(before.replace("OrderPlaced", "OrderSubmitted")))

        with it("should be published by the aggregate it is moved under, which reacts to it no more"):
            basket = _aggregate(self.moved.text, "Basket")
            expect(("#### OrderPlaced <<Domain Event>>" in basket, "emits events:\n  - OrderPlaced\n" in basket, "consumes events:" in self.moved.text)).to(equal((True, True, False)))

        with it("should be emitted on the event map by the aggregate it is moved under"):
            expect(self.moved.text).to(contain("- OrderPlaced: emitted by [Basket](#basket)"))

        with it("should be consumed by the aggregates it is linked to and by none it is unlinked from"):
            text = self.consumed.text
            expect(("consumes events:\n  - OrderPlaced" in _aggregate(text, "Book"), "consumes events:" in _aggregate(text, "Basket"))).to(equal((True, False)))

        with it("should name on the event map the aggregates it is linked to"):
            expect(self.consumed.text).to(contain("- OrderPlaced: emitted by [Order](#order); consumed by [Book](#book)\n"))

        with it("should name no consumer on the event map once unlinked from the last"):
            expect(self.unlinked.text).to(contain(_NOBODY_REACTS))

        with it("should carry the properties its payload is set to and no other"):
            text = _in_document(_EVENT, "set_payload", ["total: Money"]).text
            expect(text).to(contain("#### OrderPlaced <<Domain Event>>\n\n------\n+ total: Money\n\n"))

        with it("should be named nowhere in the document once removed"):
            shop = _in_document(_EVENT, "remove")
            named = [line for line in shop.text.splitlines() if "OrderPlaced" in line]
            # An operation that answered it keeps its type, as a block's removal leaves the types that name it.
            expect(named).to(equal(["+ place(): OrderPlaced"]))

        with context("edited in each way in turn"):
            with before.all:
                self.differing = []
                shop = DomainOnGraph()
                for edit in _EDITS_IN_TURN:
                    shop.edited(*edit)
                    if not _is_as_read(shop):
                        self.differing.append(edit)
                shop.removed()

            with it("should leave the knowledge graph holding what a read of the document gives after each edit"):
                expect(self.differing).to(be_empty)

    with context("with an event added to an aggregate whose classes code declares"):
        with before.all:
            self.edited = EditedShop("ordering/order", "new_domain_event", "OrderCancelled", _CANCELLED_PAYLOAD, code=ORDER_PY, formats=BOTH_FILES)
            self.later = DomainOnGraph(code=ORDER_PY, formats=BOTH_FILES)
            self.later.edited("ordering/order", "new_domain_event", "OrderCancelled")
            self.without_payload = self.later.code
            self.later.edited("ordering/order/order-cancelled", "set_payload", _CANCELLED_PAYLOAD)
            self.is_as_read = _is_as_read(self.edited.shop)

        with after.all:
            self.later.removed()
            self.edited.shop.removed()

        with it("should declare its class after the aggregate's classes, marked a domain event, with its payload"):
            expect(self.edited.shop.code).to(equal(ORDER_PY + _CANCELLED_PY))

        with it("should declare no class while the event has no payload, then one once its payload is set"):
            expect((self.without_payload, self.later.code)).to(equal((ORDER_PY, ORDER_PY + _CANCELLED_PY)))

        with it("should leave the knowledge graph holding what a read gives once its payload is set"):
            expect(self.later.held).to(equal(self.later.read_afresh))

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an event added to code that imports its decorators"):
        with before.all:
            self.shops = [DomainOnGraph(code=_ORDER_PY_IMPORTING, formats=BOTH_FILES) for _each in range(2)]
            self.refused = []
            for shop, given in zip(self.shops, ("domain_event", "entity")):
                (shop.root / _BLOCKS).parent.mkdir()
                (shop.root / _BLOCKS).write_text(f"def {given}(declared: type) -> type:\n    return declared\n", encoding="utf-8")
                self.refused.append(refusal_of(shop, "ordering/order", "new_domain_event", "OrderCancelled", _CANCELLED_PAYLOAD))

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should import its class's decorator from the module that gives the others"):
            # Joined to the import of that module the code has, in its order (PythonImports._with_line, card 3558b4728417).
            expect(self.shops[0].code).to(contain("\nfrom shared.blocks import aggregate_root, domain_event, entity, value_object\n"))

        with it("should be refused when that module has no such decorator, naming both"):
            expect(self.refused[1]).to(contain("marked @domain_event", f"{_BLOCKS}, which gives"))

        with it("should write no line when that module has no such decorator"):
            expect(self.shops[1].code).to(equal(_ORDER_PY_IMPORTING))

    with context("with an event its code declares renamed"):
        with before.all:
            self.before = DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING).texts()
            self.edited = EditedShop(_EVENT, "rename", "OrderSubmitted", code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING)
            self.is_as_read = _is_as_read(self.edited.shop)

        with after.all:
            self.edited.shop.removed()

        with it("should rename its class, each import of it and each name its document gives it"):
            expect(self.edited.shop.texts()).to(equal({file: text.replace("OrderPlaced", "OrderSubmitted") for file, text in self.before.items()}))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an event its code declares removed"):
        with before.all:
            self.edited = EditedShop(_EVENT, "remove", code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES)
            self.needed = [
                DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING),
                DomainOnGraph(code=_ORDER_PY_WITH_EVENT + "\n\nFIRST = OrderPlaced(OrderId(1))\n", formats=BOTH_FILES),
            ]
            self.before = [shop.texts() for shop in self.needed]
            self.refused = [refusal_of(shop, _EVENT, "remove") for shop in self.needed]
            self.is_as_read = _is_as_read(self.edited.shop)

        with after.all:
            for shop in self.needed:
                shop.removed()
            self.edited.shop.removed()

        with it("should take its class out of the code with its decorator"):
            expect(self.edited.shop.code).to(equal(ORDER_PY))

        with it("should take its card out of the document"):
            expect(self.edited.shop.text).not_to(contain("#### OrderPlaced"))

        with it("should answer each line of the document and the code that still names it as a type"):
            at = self.edited.shop.text.splitlines().index("+ place(): OrderPlaced") + 1
            expect(self.edited.answered.mentions_left).to(equal([f"{DOCUMENT} line {at}: + place(): OrderPlaced", _numbered(self.edited.shop, "def place(self) -> OrderPlaced:")]))

        with it("should answer each aggregate that reacted to it"):
            expect(self.edited.answered.reactions_taken_out).to(equal(["ordering/basket"]))

        with it("should be refused while another file imports its class or the code makes one, naming the file"):
            expect([f"{reading} still reads its class OrderPlaced" in refused for reading, refused in zip((BASKET_CODE, CODE), self.refused)]).to(equal([True, True]))

        with it("should write no line where it is refused"):
            expect([shop.texts() for shop in self.needed]).to(equal(self.before))

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an event its code declares taken off the aggregates that react to it"):
        with before.all:
            self.read = [DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING), _in_typescript(_ORDER_TS_WITH_EVENT, _BASKET_TS_REACTING)]
            self.before = [shop.texts() for shop in self.read]
            self.refused = [refusal_of(shop, _EVENT, "unlink", "consumers", "ordering/basket") for shop in self.read]
            self.relink_refused = refusal_of(self.read[0], _EVENT, "relink", "consumers", "ordering/basket", "catalogue/book")
            self.unread = [DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY), _in_typescript(_ORDER_TS_WITH_EVENT, _BASKET_TS_CODE)]
            for shop in self.unread:
                shop.edited(_EVENT, "unlink", "consumers", "ordering/basket")
            self.is_as_read = [_is_as_read(shop) for shop in self.unread]

        with after.all:
            for shop in (*self.read, *self.unread):
                shop.removed()

        with it("should be refused while that aggregate's code reads its class, naming the file"):
            expect([f"{file} still reads its class OrderPlaced" in refused for file, refused in zip((BASKET_CODE, _BASKET_TS), self.refused)]).to(equal([True, True]))

        with it("should be refused as well when another aggregate is to react to it in that one's place"):
            expect(self.relink_refused).to(contain(f"{BASKET_CODE} still reads its class OrderPlaced"))

        with it("should write no line where it is refused"):
            expect([shop.texts() for shop in self.read]).to(equal(self.before))

        with it("should be reacted to by nobody in the document where that code does not read it"):
            expect([_NOBODY_REACTS in shop.text and "consumes events:" not in shop.text for shop in self.unread]).to(equal([True, True]))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal([True, True]))

    with context("with an event whose constructor a person wrote more in given another payload"):
        with before.all:
            self.added = DomainOnGraph(code=_ORDER_PY_WITH_EVENT + _WRITTEN_MORE, formats=BOTH_FILES)
            self.added_answer = self.added.edited(_EVENT, "set_payload", ["orderId: OrderId", "total: Money"])
            self.in_typescript = _in_typescript(_ORDER_TS_WRITTEN_MORE, _BASKET_TS_CODE)
            self.in_typescript.edited(_EVENT, "set_payload", ["orderId: OrderId", "total: Money"])
            self.worked_out = DomainOnGraph(code=_ORDER_PY_WITH_EVENT.replace("        self.orderId = orderId\n", _WORKED_OUT), formats=BOTH_FILES)
            self.left = self.worked_out.edited(_EVENT, "set_payload", ["orderId: OrderId", "total: Money"]).code_left_alone
            self.still_naming = DomainOnGraph(code=_ORDER_PY_WITH_EVENT + "        self.first = orderId\n", formats=BOTH_FILES)
            self.naming_left = self.still_naming.edited(_EVENT, "set_payload", []).told_with_answer
            self.under_condition = DomainOnGraph(code=_ORDER_PY_WITH_EVENT.replace("        self.orderId = orderId\n", "        if True:\n            self.orderId = orderId\n") + _WRITTEN_MORE, formats=BOTH_FILES)
            self.under_condition.edited(_EVENT, "set_payload", [])
            self.is_as_read = [_is_as_read(shop) for shop in (self.added, self.in_typescript, self.worked_out)]

        with after.all:
            for shop in (self.added, self.in_typescript, self.worked_out, self.still_naming, self.under_condition):
                shop.removed()

        with it("should have it take and set a property added beside the others, every other line as it was"):
            setting = "    orderId: OrderId\n    total: Money\n\n    def __init__(self, orderId: OrderId, total: Money) -> None:\n        self.orderId = orderId\n        self.total = total\n"
            expect(self.added.code).to(equal(_ORDER_PY_WITH_EVENT.replace(_PLACED_PY, _PLACED_PY[: _PLACED_PY.index("    orderId")] + setting) + _WRITTEN_MORE))

        with it("should leave nothing for a person to look at there"):
            expect(self.added_answer.code_left_alone).to(be_empty)

        with it("should have it declare a property added where it declares the others, in TypeScript"):
            expect(self.in_typescript.texts()[_ORDER_TS]).to(contain("  constructor(readonly orderId: OrderId, readonly total: Money) {\n    this.seen = new Set();\n  }\n"))

        with it("should keep it as it was where it only works the others out"):
            expect(self.worked_out.code).to(contain("    total: Money\n\n    def __init__(self, orderId: OrderId) -> None:\n" + _WORKED_OUT))

        with it("should answer the file and the line of one that sets a property added nowhere"):
            expect(self.left).to(equal([_numbered(self.worked_out, "def __init__(self, orderId: OrderId) -> None:")]))

        with it("should answer the file and the line that still names a property taken off"):
            expect(self.naming_left).to(equal({"code_left_alone": [_numbered(self.still_naming, "self.first = orderId")]}))

        with it("should leave a condition with nothing to run where it set one taken off there alone"):
            expect(self.under_condition.code).to(contain("    def __init__(self) -> None:\n        if True:\n            pass\n        self._seen = set()\n"))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal([True] * 3))

    with context("with an event its code declares given another payload"):
        with before.all:
            self.edited = EditedShop(_EVENT, "set_payload", ["orderId: OrderNumber", "total: Money"], code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES)
            self.written_more = DomainOnGraph(code=_ORDER_PY_WITH_EVENT + _WRITTEN_MORE, formats=BOTH_FILES)
            self.written_more.edited(_EVENT, "set_payload", ["total: Money"])
            self.is_as_read = _is_as_read(self.edited.shop)

        with after.all:
            self.written_more.removed()
            self.edited.shop.removed()

        with it("should have its class carry the properties it is given and no other"):
            carrying = """    orderId: OrderNumber
    total: Money

    def __init__(self, orderId: OrderNumber, total: Money) -> None:
        self.orderId = orderId
        self.total = total
"""
            expect(self.edited.shop.code).to(equal(_ORDER_PY_WITH_EVENT.replace(_PLACED_PY, _PLACED_PY[: _PLACED_PY.index("    orderId")] + carrying)))

        with it("should have its card carry the properties it is given"):
            expect(self.edited.shop.text).to(contain("#### OrderPlaced <<Domain Event>>\n\n------\n+ orderId: OrderNumber\n+ total: Money\n"))

        with it("should keep what a person wrote in its constructor and its methods"):
            expect(self.written_more.code).to(contain("    total: Money\n\n    def __init__(self, total: Money) -> None:\n        self.total = total\n" + _WRITTEN_MORE))

        with it("should leave the knowledge graph holding what a read gives of what a person wrote"):
            expect(self.written_more.held).to(equal(self.written_more.read_afresh))

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an event its code declares moved under another aggregate"):
        with before.all:
            self.edited = EditedShop(_EVENT, "move_under", "ordering/basket", code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY)
            self.unread = DomainOpenedByNames(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY)
            self.unread.edited(_EVENT, "move_under", "ordering/basket")
            self.undeclared = DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES)
            self.before = self.undeclared.texts()
            self.refused = refusal_of(self.undeclared, _EVENT, "move_under", "ordering/basket")
            self.is_as_read = _is_as_read(self.edited.shop)

        with after.all:
            self.undeclared.removed()
            self.unread.removed()
            self.edited.shop.removed()

        with it("should move its class to the code of the aggregate that publishes it now"):
            expect(self.edited.shop.texts()[BASKET_CODE]).to(equal(BASKET_PY + _PLACED_PY.replace("custom · Order", "custom · Basket")))

        with it("should have the code it left import it, where that still names it"):
            expect(self.edited.shop.texts()[CODE]).to(equal(ORDER_PY.replace("annotations\n", "annotations\n\nfrom ordering.basket.basket import OrderPlaced\n", 1)))

        with it("should move its class there too when the graph has not read that aggregate's code yet"):
            expect(self.unread.texts()).to(equal(self.edited.shop.texts()))

        with it("should keep no failed write of the code in the change log"):
            expect(self.edited.shop.practice.reading.graph.changes.failure_of("python")).to(equal(""))

        with it("should be refused when no code declares a class of that aggregate"):
            expect(self.refused).to(contain("no code declares a class of ordering/basket"))

        with it("should write no line where it is refused"):
            expect(self.undeclared.texts()).to(equal(self.before))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an event of an aggregate declared in TypeScript"):
        with before.all:
            self.shop = DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_WITH_EVENT})
            self.shop.edited(_EVENT, "set_payload", ["orderId: OrderNumber", "total: Money"])
            self.shop.edited("ordering/order", "new_domain_event", "OrderCancelled", ["reason: Reason"])
            self.written = self.shop.texts()[_ORDER_TS]
            self.is_as_read = _is_as_read(self.shop)
            self.answered = self.shop.edited(_EVENT, "remove")
            self.still = DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_WITH_EVENT, _BASKET_TS: _BASKET_TS_CODE})
            before = self.still.texts()
            self.move_refused = refusal_of(self.still, _EVENT, "move_under", "ordering/basket")
            self.is_as_it_was = self.still.texts() == before

        with after.all:
            self.shop.removed()
            self.still.removed()

        with it("should have the constructor that declares its payload declare the new one"):
            expect(self.written).to(contain("export class OrderPlaced {\n  constructor(readonly orderId: OrderNumber, readonly total: Money) {}\n}\n"))

        with it("should export the class of one added, as the classes beside it are"):
            expect(self.written).to(contain("@DomainEvent()\nexport class OrderCancelled {\n  reason: Reason;\n"))

        with it("should answer each aggregate that reacted to one removed"):
            expect(self.answered.reactions_taken_out).to(equal(["ordering/basket"]))

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.is_as_read).to(equal(True))

        with it("should refuse moving it to another aggregate, saying why and what to do, writing no line"):
            said = [each in self.move_refused for each in (f"{_ORDER_TS} is written in typescript", f"Move its code to {_BASKET_TS} and its card by hand")]
            expect((*said, self.is_as_it_was)).to(equal((True, True, True)))

    with context("with an event whose code cannot be written"):
        with before.all:
            self.before = DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY).texts()
            self.tried = []
            for edit in _CODE_EDITS:
                shop = DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY)
                self.tried.append((edit, shop, shop.failure_writing(CODE, *edit)))
            self.clears = DomainOnGraph(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING, context_files={**CONTEXT_FILES, _CLEARING: _CLEARING_CARD})
            self.clear_failed = self.clears.failure_writing(BASKET_CODE, _EVENT, "rename", "OrderSubmitted")
            self.unlike_a_read = [edit[1] for edit, shop, _failed in self.tried if shop.held != shop.read_afresh]

        with after.all:
            self.clears.removed()
            for _edit, shop, _failed in self.tried:
                shop.removed()

        with it("should leave another model document that names its class as it was, when the file importing it cannot be written"):
            expect((self.clears.texts()[_CLEARING], self.clear_failed is None)).to(equal((_CLEARING_CARD, False)))

        with it("should leave the document and the code as they were, whichever edit it is"):
            expect([edit[1] for edit, shop, failed in self.tried if failed is None or shop.texts() != self.before]).to(be_empty)

        with it("should leave the knowledge graph holding what a read of both files gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("with a name no event may have"):
        with before.all:
            shop = _in_document("catalogue/book", "new_domain_event", "BookRepriced")
            self.published_already = [
                refusal_of(shop, "catalogue/book", "new_domain_event", "OrderPlaced"),
                refusal_of(shop, "catalogue/book/book-repriced", "rename", "OrderPlaced"),
            ]
            self.refused = [refusal_of(DomainOnGraph(), "ordering/order", "new_domain_event", name) for name in _NO_FACTS]
            self.refused.append(refusal_of(DomainOnGraph(), _EVENT, "rename", "PlaceOrder"))
            self.facts_refused = [name for name in _FACTS if refusal_of(DomainOnGraph(), "ordering/order", "new_domain_event", name)]

        with it("should refuse a name another aggregate publishes an event by, naming that aggregate and writing no line"):
            expect(["ordering/order publishes OrderPlaced" in each for each in self.published_already]).to(equal([True, True]))

        with it("should refuse a name that tells no fact in the past tense, writing no line"):
            expect(["past tense" in each for each in self.refused]).to(equal([True] * 5))

        with it("should take a fact whose verb is irregular or is not the last word"):
            expect(self.facts_refused).to(be_empty)

    with context("with an event whose class holds more than its payload"):
        with before.all:
            self.shops = [DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ORDER_TS_OWN}), DomainOnGraph(code=_ORDER_PY_OWN, formats=BOTH_FILES)]
            self.told = [shop.edited(_EVENT, "set_payload", ["orderId: OrderId", "total: Money"]).code_left_alone for shop in self.shops]
            self.is_as_read = [_is_as_read(shop) for shop in self.shops]

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should keep a private field, a constant and one the class holds for every event"):
            held = [_OWN_TS + "  constructor(readonly orderId: OrderId, private readonly clock: Clock, readonly total: Money) {}" in self.shops[0].texts()[_ORDER_TS], "    VERSION: ClassVar[int] = 1\n    orderId: OrderId\n" in self.shops[1].code]
            expect(held).to(equal([True, True]))

        with it("should keep a field its card never named, answering its file and its line"):
            expect(self.told[1]).to(equal([_numbered(self.shops[1], "late: bool")]))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal([True, True]))

    with context("with an event that may be made without one of its properties"):
        with before.all:
            self.without, self.retyped, self.beside = (_in_typescript_at() for _each in range(3))
            self.without.edited(_EVENT, "set_payload", ["orderId: OrderId"])
            self.retyped.edited(_EVENT, "set_payload", ["orderId: OrderId", "at: Moment"])
            self.beside.edited(_EVENT, "set_payload", ["orderId: OrderId", "at: Date", "total: Money"])
            self.as_data_class = DomainOnGraph(code=_ORDER_PY_AT, text=_BOOKSHOP_AT, formats=BOTH_FILES)
            self.as_data_class.edited(_EVENT, "set_payload", ["orderId: OrderId", "at: int", "total: Money"])
            self.shops = [self.without, self.retyped, self.beside, self.as_data_class]
            self.is_as_read = [_is_as_read(shop) for shop in self.shops]

        with after.all:
            for shop in self.shops:
                shop.removed()

        with it("should take that one off alone, what a person wrote in its constructor as it was"):
            expect(self.without.texts()[_ORDER_TS]).to(equal(_ORDER_TS_AT.replace(", readonly at?: Date", "")))

        with it("should give that one the type its payload gives it"):
            expect(self.retyped.texts()[_ORDER_TS]).to(contain("constructor(readonly orderId: OrderId, readonly at?: Moment) {\n    log(orderId);\n  }"))

        with it("should have a property added go before that one"):
            added = ["constructor(readonly orderId: OrderId, readonly total: Money, readonly at?: Date) {" in self.beside.texts()[_ORDER_TS], "    orderId: OrderId\n    total: Money\n    at: int = 0\n" in self.as_data_class.code]
            expect(added).to(equal([True, True]))

        with it("should leave the knowledge graph holding what a read of every file gives"):
            expect(self.is_as_read).to(equal([True] * 4))

    with context("with an event that other code makes"):
        with before.all:
            self.shop = DomainOpenedByNames(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, other_code={_VAN: _VAN_PY})
            self.retyped, self.added = (self.shop.edited(_EVENT, "set_payload", payload).code_left_alone for payload in (["orderId: OrderNumber"], ["orderId: OrderNumber", "total: Money"]))

        with after.all:
            self.shop.removed()

        with it("should answer the file and the line of each place that makes it once it takes something else"):
            expect(self.added).to(equal([f"{_VAN} line 6: return OrderPlaced(1)  # OrderPlaced(2) was the old one"]))

        with it("should answer none of them while it takes what it took"):
            expect(self.retyped).to(be_empty)

    with context("with code the knowledge graph has not read yet"):
        with before.all:
            self.reacting = DomainOpenedByNames(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=_BASKET_PY_REACTING)
            self.refused = [refusal_of(self.reacting, _EVENT, "unlink", "consumers", "ordering/basket"), refusal_of(self.reacting, _EVENT, "relink", "consumers", "ordering/basket", "catalogue/book")]
            self.unlike_a_read = []
            for edit in (*_CODE_EDITS, (_EVENT, "link", "consumers", "catalogue/book"), (_EVENT, "unlink", "consumers", "ordering/basket")):
                unread, read = (kind(code=_ORDER_PY_WITH_EVENT, formats=BOTH_FILES, basket_code=BASKET_PY) for kind in (DomainOpenedByNames, DomainOnGraph))
                for shop in (unread, read):
                    shop.edited(*edit)
                if unread.texts() != read.texts():
                    self.unlike_a_read.append(edit)
                for shop in (unread, read):
                    shop.removed()

        with after.all:
            self.reacting.removed()

        with it("should refuse taking an event off an aggregate whose code reads its class, or another in its place"):
            expect([f"{BASKET_CODE} still reads its class OrderPlaced" in refused for refused in self.refused]).to(equal([True, True]))

        with it("should write what it writes with every file read, whichever edit it is"):
            expect(self.unlike_a_read).to(be_empty)
