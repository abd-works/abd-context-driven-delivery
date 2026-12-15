"""An aggregate two domain models head, each drawing building blocks the other does not: every block is on the graph, in
the document that describes it, and its tools edit it there (card 73f62b9364a9)."""

from expects import be_empty, be_none, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, CONTEXT_FILES, DOCUMENT, DomainOnGraph, DomainOpenedByNames, refusal_of

_SECOND = "ordering/.context/domain-model.md"
_ORDER = "ordering/order"
_CARDS = """#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId
+ onlyHere: int

#### Discount <<Value Object>>

------
+ percent: int
+ on: Order

#### Pricing <<Domain Service>>

------
----
+ price(order: Order): Discount

#### OrderPaid <<Domain Event>>

------
+ orderId: OrderId
"""
_TEXT = f"# Domain Model\n\n## Ordering\n\n### Order\n\n{_CARDS}"
_OF_THE_SECOND = [f"{_ORDER}/{name}" for name in ("discount", "pricing", "order-paid")]
# Each edit of a block or an aggregate, with the words the second document then writes in place of others.
_EDITS = {
    "a block renamed": ((f"{_ORDER}/discount", "rename", "Rebate"), (("Discount", "Rebate"),)),
    "a member added": ((f"{_ORDER}/discount", "new_member", "+ reason: Reason"), (("+ on: Order\n", "+ on: Order\n+ reason: Reason\n"),)),
    "a service handed another aggregate": ((f"{_ORDER}/pricing", "unlink", "worksOn", _ORDER), (("price(order: Order)", "price()"),)),
    "an event renamed": ((f"{_ORDER}/order-paid", "rename", "OrderSettled"), (("OrderPaid", "OrderSettled"),)),
    "an event's payload set": ((f"{_ORDER}/order-paid", "set_payload", ["total: Money"]), (("<<Domain Event>>\n\n------\n+ orderId: OrderId", "<<Domain Event>>\n\n------\n+ total: Money"),)),
    "an aggregate taken out of the first": ((_ORDER, "remove"), ()),
    "an aggregate moved in the first": ((_ORDER, "move_under", "catalogue"), ()),
}


def _shop(second: str = _TEXT, kind: type = DomainOnGraph) -> DomainOnGraph:
    return kind(basket_code=BASKET_PY, context_files={**CONTEXT_FILES, _SECOND: second})


def _places(shop: DomainOnGraph, paths: list[str]) -> dict[str, tuple[str, str]]:
    """The file and the line of each of paths, by path."""
    root = shop.root
    return {path: (node.source.file.replace("\\", "/"), (root / node.source.file).read_text(encoding="utf-8").splitlines()[node.source.start_line - 1]) for path in paths if (node := shop.node(path)) is not None}


with description("an aggregate two domain models describe") as self:
    with before.all:
        self.shops = [_shop(), _shop(kind=DomainOpenedByNames)]
        self.shops[1].opened()

    with it("should hold each block only the second draws, at its card there, read whole or opened by names"):
        held = {f"{_ORDER}/discount": "#### Discount <<Value Object>>", f"{_ORDER}/pricing": "#### Pricing <<Domain Service>>", f"{_ORDER}/order-paid": "#### OrderPaid <<Domain Event>>"}
        expect([_places(shop, _OF_THE_SECOND) for shop in self.shops]).to(equal([{path: (_SECOND, line) for path, line in held.items()}] * 2))

    with it("should hold a block both draw as the first draws it"):
        root, alone = self.shops[0].node(f"{_ORDER}/order"), self.shops[0].node(f"{_ORDER}/order/only-here")
        expect((root.source.file.replace("\\", "/"), alone)).to(equal((DOCUMENT, None)))

    with it("should join a type to the block it names, whichever of the two draws that block"):
        index = self.shops[0].practice.reading.in_graph.edge_index
        named = {path: [edge.child.path for edge in index.from_parent(kind, self.shops[0].node(path))] for path, kind in ((f"{_ORDER}/discount/on", "hasType"), (f"{_ORDER}/pricing", "worksOn"), (f"{_ORDER}/pricing/price", "returnType"))}
        expect(named).to(equal({f"{_ORDER}/discount/on": [f"{_ORDER}/order"], f"{_ORDER}/pricing": [_ORDER], f"{_ORDER}/pricing/price": [f"{_ORDER}/discount"]}))

    with it("should keep the one root the first gives it"):
        shop = _shop(_TEXT.replace("#### Order <<", "#### Purchase <<"))
        expect(shop.node(f"{_ORDER}/purchase")).to(be_none)

    with context("edited"):
        with before.all:
            self.second, self.unlike_a_read = {}, []
            for said, (edit, _replaced) in _EDITS.items():
                shop = _shop()
                path, tool, *arguments = edit
                shop.edited(path, tool, *arguments)
                self.second[said] = (shop.root / _SECOND).read_text(encoding="utf-8")
                if shop.held != shop.read_afresh:
                    self.unlike_a_read.append(said)
                shop.removed()

        with it("should have the second document write what the edit changes of it, and nothing else"):
            expected = {}
            for said, (_edit, replaced) in _EDITS.items():
                expected[said] = _TEXT
                for old, new in replaced:
                    expected[said] = expected[said].replace(old, new)
            expect(self.second).to(equal(expected))

        with it("should leave the knowledge graph holding what a read of both gives"):
            expect(self.unlike_a_read).to(be_empty)

    with context("whose event only the second draws, reacted to by an aggregate only the first does"):
        with before.all:
            self.refused = refusal_of(_shop(), f"{_ORDER}/order-paid", "link", "consumers", "ordering/basket")

        with it("should be refused, saying that its document does not describe that aggregate"):
            expect(self.refused).to(contain(f"ordering/basket is not described in the document that describes {_ORDER}/order-paid"))
