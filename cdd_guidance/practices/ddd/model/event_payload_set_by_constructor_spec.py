"""An event whose class declares its properties on no line of their own: its constructor alone sets them, or a getter
answers a private one. Each edit of its payload finds them there, under the name its language gives them, so it adds no
second one and leaves none behind untold (card 593fe059c14b)."""

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, BOTH_FILES, CODE, ORDER_PY, DomainOnGraph, DomainOpenedByNames, refusal_of

_ORDER, _EVENT = "ordering/order", "ordering/order/order-placed"
# Order's code with the class of OrderPlaced below its classes, up to its constructor.
_HEAD_PY = ORDER_PY + '''

@domain_event
class OrderPlaced:
    """Module: Ordering | custom · Order"""

'''
_CONSTRUCTORS = {
    "in Python's case": "    def __init__(self, order_id: OrderId) -> None:\n        self.order_id = order_id\n",
    "handed by name": "    def __init__(self, *, orderId: OrderId) -> None:\n        self.orderId = orderId\n",
    "doing more": "    def __init__(self, orderId: OrderId) -> None:\n        super().__init__()\n        self.orderId = orderId\n",
}
# What each constructor is once the event carries a total too, only a total, its order by another type, and nothing.
_PAYLOADS = {
    "one more": ["orderId: OrderId", "total: Money"],
    "another instead": ["total: Money"],
    "another type": ["orderId: Title"],
    "nothing": [],
}
_LEFT = {
    ("in Python's case", "one more"): "    def __init__(self, order_id: OrderId, total: Money) -> None:\n        self.order_id = order_id\n        self.total = total\n",
    ("in Python's case", "another instead"): "    def __init__(self, total: Money) -> None:\n        self.total = total\n",
    ("in Python's case", "another type"): "    def __init__(self, order_id: Title) -> None:\n        self.order_id = order_id\n",
    ("in Python's case", "nothing"): "    def __init__(self) -> None:\n        pass\n",
    ("handed by name", "one more"): "    def __init__(self, *, orderId: OrderId, total: Money) -> None:\n        self.orderId = orderId\n        self.total = total\n",
    ("handed by name", "another instead"): "    def __init__(self, *, total: Money) -> None:\n        self.total = total\n",
    ("handed by name", "another type"): "    def __init__(self, *, orderId: Title) -> None:\n        self.orderId = orderId\n",
    ("handed by name", "nothing"): "    def __init__(self) -> None:\n        pass\n",
    ("doing more", "one more"): "    def __init__(self, orderId: OrderId, total: Money) -> None:\n        super().__init__()\n        self.orderId = orderId\n        self.total = total\n",
    ("doing more", "another instead"): "    def __init__(self, total: Money) -> None:\n        super().__init__()\n        self.total = total\n",
    ("doing more", "another type"): "    def __init__(self, orderId: Title) -> None:\n        super().__init__()\n        self.orderId = orderId\n",
    ("doing more", "nothing"): "    def __init__(self) -> None:\n        super().__init__()\n",
}
# An event whose constructor does something else with what it takes, which an edit takes off.
_CHECKED = "    def __init__(self, orderId: OrderId) -> None:\n        if not orderId:\n            raise ValueError\n        self.orderId = orderId\n"
_ORDER_TS = "ordering/order/order.ts"
_IN_TYPESCRIPT = {"model": ["markdown"], "tactics": ["typescript"]}
_ANSWERED_TS = """/** Module: Ordering | custom · Order */
@AggregateRoot()
@Entity()
export class Order {
  orderId: OrderId;
}

/** Module: Ordering | custom · Order */
@DomainEvent()
export class OrderPlaced {
  private _orderId: OrderId;
  constructor(orderId: OrderId) {
    this._orderId = orderId;
  }
  get orderId(): OrderId {
    return this._orderId;
  }
}
"""

_IN_JAVASCRIPT = {"model": ["markdown"], "tactics": ["javascript"]}
_ORDER_JS = "ordering/order/order.js"
_MARKED_JS = """/** Module: Ordering | custom · Order */
@AggregateRoot()
@Entity()
export class Order {
  constructor(orderId) {
    this.orderId = orderId;
  }
}

/** Module: Ordering | custom · Order */
@DomainEvent()
export class OrderPlaced {
  constructor(orderId) {
    this.orderId = orderId;
  }
}
"""
_LEFT_JS = {
    "one more": "constructor(orderId, total) {\n    this.orderId = orderId;\n    this.total = total;\n  }\n}\n",
    "another instead": "constructor(total) {\n    this.total = total;\n  }\n}\n",
    "another type": "constructor(orderId) {\n    this.orderId = orderId;\n  }\n}\n",
    "nothing": "constructor() {\n  }\n}\n",
}


def _shops(constructor: str) -> list[DomainOnGraph]:
    """The bookshop whose OrderPlaced is declared by constructor alone, in a graph read whole and in one opened by names."""
    return [kind(code=_HEAD_PY + constructor, basket_code=BASKET_PY, formats=BOTH_FILES) for kind in (DomainOnGraph, DomainOpenedByNames)]


with description("an event whose constructor alone sets its properties") as self:
    with context("given another payload"):
        with before.all:
            self.written, self.unlike_a_read = {}, []
            for named, constructor in _CONSTRUCTORS.items():
                for said, payload in _PAYLOADS.items():
                    for shop in _shops(constructor):
                        shop.edited(_EVENT, "set_payload", payload)
                        self.written.setdefault((named, said), []).append(shop.code.partition("class OrderPlaced")[2].partition("\n    def ")[2])
                        if not isinstance(shop, DomainOpenedByNames) and shop.held != shop.read_afresh:
                            self.unlike_a_read.append((named, said))
                        shop.removed()

        with it("should have its constructor take and set each property it carries, once, and no other"):
            expect(self.written).to(equal({key: [left.removeprefix("    def ")] * 2 for key, left in _LEFT.items()}))

        with it("should leave the knowledge graph holding what a read of the files gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("whose constructor does more with one taken off"):
        with before.all:
            self.told = [shop.edited(_EVENT, "set_payload", ["total: Money"]).code_left_alone for shop in _shops(_CHECKED)]

        with it("should answer each line that still names it"):
            line = _HEAD_PY.count("\n") + 2
            expect(self.told).to(equal([[f"{CODE} line {line}: if not orderId:"]] * 2))

    with context("given a type no file of its code gives"):
        with before.all:
            edits = ((_EVENT, "set_payload", ["orderId: OrderId", "why: Reason"]), (_ORDER, "new_domain_event", "OrderCancelled", ["who: Person"]))
            self.told = [[shop.edited(*edit)._edited.told_with_answer["imports_missing"] for edit in edits] for shop in _shops(_CONSTRUCTORS["doing more"])]

        with it("should answer where to import it, for an event given it and one added with it"):
            said = [[[line.partition(": ")[2] for line in each] for each in pair] for pair in self.told]
            expect(said).to(equal([[["nothing gives it Reason; import it there"], ["nothing gives it Person; import it there"]]] * 2))

    with context("in JavaScript, given another payload"):
        with before.all:
            self.written = {}
            for said, payload in _PAYLOADS.items():
                for kind in (DomainOnGraph, DomainOpenedByNames):
                    shop = kind(formats=_IN_JAVASCRIPT, other_code={_ORDER_JS: _MARKED_JS})
                    shop.edited(_EVENT, "set_payload", payload)
                    self.written.setdefault(said, []).append((shop.root / _ORDER_JS).read_text(encoding="utf-8").partition("class OrderPlaced {\n  ")[2])
                    shop.removed()

        with it("should have its constructor take and set each property it carries"):
            expect(self.written).to(equal({said: [left] * 2 for said, left in _LEFT_JS.items()}))


with description("an event whose getter answers a private property") as self:
    with before.all:
        self.code, self.told = {}, {}
        for said, payload in _PAYLOADS.items():
            shop = DomainOnGraph(formats=_IN_TYPESCRIPT, other_code={_ORDER_TS: _ANSWERED_TS})
            self.told[said] = [line.partition(": ")[2] for line in shop.edited(_EVENT, "set_payload", payload).code_left_alone]
            self.code[said] = (shop.root / _ORDER_TS).read_text(encoding="utf-8")
            shop.removed()

    with it("should be given no second property of its name"):
        expect([said for said, code in self.code.items() if code.replace("  total: Money;\n", "") != _ANSWERED_TS]).to(be_empty)

    with it("should answer the lines a person is to change, once it is taken off or of another type"):
        naming = ["constructor(orderId: OrderId) {", "this._orderId = orderId;", "get orderId(): OrderId {"]
        expect(self.told).to(equal({"one more": naming[:1], "another instead": naming, "another type": naming[2:], "nothing": naming}))


with description("a payload that names one property twice") as self:
    with it("should be refused, in whichever case each name is written, on the event it is given and on one added"):
        twice = ["orderId: OrderId", "order_id: Money"]
        shops = [DomainOnGraph() for _each in range(2)]
        refused = [refusal_of(shops[0], _EVENT, "set_payload", twice), refusal_of(shops[1], _ORDER, "new_domain_event", "OrderCancelled", twice)]
        why = "the payload names orderId twice, `orderId: OrderId` and `order_id: Money`; name each property once"
        expect([why in each for each in refused]).to(equal([True, True]))
