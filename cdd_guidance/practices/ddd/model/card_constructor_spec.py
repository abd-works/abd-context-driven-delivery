"""The constructor a person wrote on the card of a service or an event, through the edits that change what it says: the
name of its class, what its event carries, and what its service works on. No card DDD draws writes one, so each edit must
find the person's line itself."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_PY, BOOKSHOP, BOTH_FILES, ORDER_PY, DomainOnGraph, DomainOpenedByNames

_SERVICE, _EVENT, _BASKET = "ordering/order/checkout", "ordering/order/order-placed", "ordering/basket"
_CODED = {"code": ORDER_PY, "basket_code": BASKET_PY, "formats": BOTH_FILES}
_PLACES = ("above its members", "among its operations")


def _with_constructor(name: str, kind: str, members: str, line: str, place: str) -> tuple[str, str]:
    """The card of name as the bookshop writes it, with its members, and that card with line at place."""
    heading, divider = f"#### {name} <<{kind}>>\n\n", "------\n"
    if place == _PLACES[0]:
        return f"{heading}{divider}{members}", f"{heading}{line}\n\n{divider}{members}"
    below = members.replace("----\n", f"----\n{line}\n") if "----\n" in members else f"{members}----\n{line}\n"
    return f"{heading}{divider}{members}", f"{heading}{divider}{below}"


_CHECKOUT = ("Checkout", "Domain Service", "----\n+ checkOut(order: Order): void\n")
_PLACED = ("OrderPlaced", "Domain Event", "+ orderId: OrderId\n")
# Each edit: the card it is made on, with the constructor's line, the edit, and the line it leaves.
_EDITS = {
    "the service renamed": (_CHECKOUT, "+ Checkout(clock: Clock)", (_SERVICE, "rename", "Till"), "+ Till(clock: Clock)"),
    "the service given one more aggregate": (_CHECKOUT, "+ Checkout(clock: Clock)", (_SERVICE, "link", "worksOn", _BASKET), "+ Checkout(clock: Clock)"),
    "the event renamed": (_PLACED, "+ OrderPlaced(orderId: OrderId)", (_EVENT, "rename", "OrderSubmitted"), "+ OrderSubmitted(orderId: OrderId)"),
    "the event carrying one more": (_PLACED, "+ OrderPlaced(orderId: OrderId)", (_EVENT, "set_payload", ["orderId: OrderId", "total: Money"]), "+ OrderPlaced(orderId: OrderId, total: Money)"),
    "the event carrying another instead": (_PLACED, "+ OrderPlaced(orderId: OrderId)", (_EVENT, "set_payload", ["total: Money"]), "+ OrderPlaced(total: Money)"),
    "the event carrying it as another type": (_PLACED, "+ OrderPlaced(order_id: OrderId)", (_EVENT, "set_payload", ["orderId: string"]), "+ OrderPlaced(order_id: string)"),
}


def _constructors(text: str, name: str) -> list[str]:
    """Each line of the card of name in text that writes a constructor of it, by its old name or its new one."""
    card = next(section for section in text.split("\n#### ") if section.startswith(name))
    return [line for line in card.splitlines() if line.startswith(("+ Checkout(", "+ Till(", "+ OrderPlaced(", "+ OrderSubmitted("))]


with description("the constructor a person wrote on a card") as self:
    with before.all:
        self.written, self.expected, self.as_read = {}, {}, {}
        for said, (card, line, edit, left) in _EDITS.items():
            for place in _PLACES:
                for coded, kind in (({}, DomainOnGraph), (_CODED, DomainOnGraph), (_CODED, DomainOpenedByNames)):
                    was, now = _with_constructor(*card, line, place)
                    assert was in BOOKSHOP, was
                    shop = kind(text=BOOKSHOP.replace(was, now), **coded)
                    shop.edited(*edit)
                    key = (said, place, kind.__name__, bool(coded))
                    self.expected[key] = [left]
                    self.written[key] = _constructors(shop.text, left.removeprefix("+ ").partition("(")[0])
                    # One opened by names links what it read in the order it read it, so a whole read is compared.
                    self.as_read[key] = isinstance(shop, DomainOpenedByNames) or shop.held == shop.read_afresh
                    shop.removed()

    with context("whose service or event an edit changes"):
        with it("should say what the edit made true, on its one line"):
            expect(self.written).to(equal(self.expected))

        with it("should leave the knowledge graph holding what a read of the files gives"):
            expect({key for key, is_read in self.as_read.items() if not is_read}).to(equal(set()))
