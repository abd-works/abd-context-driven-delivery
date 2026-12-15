"""The event map of a domain document as a person writes it: the table of `templates/tactics.md`, one whose aggregates
are named in words, and none at all beside the `emits events:` lists. Each edit of an event keeps the section true, or
is refused saying which line to write and how (card 593fe059c14b)."""

from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DomainOnGraph, DomainOpenedByNames, refusal_of

_ORDER, _BASKET, _BOOK, _EVENT = "ordering/order", "ordering/basket", "catalogue/book", "ordering/order/order-placed"
_ABOVE, _, _ = BOOKSHOP.partition("## Event Map")


def _filled(template: str, *said: str) -> str:
    """template with each of its placeholders, in their order, filled by one of said."""
    filled = template
    for each in said:
        opens, _, rest = filled.partition("{{")
        filled = opens + each + rest.partition("}}")[2]
    return filled


_TEMPLATE = (Path(__file__).parents[1] / "templates" / "tactics.md").read_text(encoding="utf-8")
_TABLE = _filled("## Event map" + _TEMPLATE.rpartition("## Event map")[2], "OrderPlaced", "Order", "order", "place", "Basket", "basket", "Till").rstrip("\n") + "\n"
_ROW = "| OrderPlaced | [Order](#order) | place | [Basket](#basket), Till |\n"
_WORDS_ROW = "| OrderPlaced | Order | place | Basket |\n"
_WORDS = _TABLE.replace(_ROW, _WORDS_ROW)
_CONSUMERS = "consumers"
# The row of each edit of the event in the table of the template.
_EDITS = {
    "renamed": ((_EVENT, "rename", "OrderSubmitted"), "| OrderSubmitted | [Order](#order) | place | [Basket](#basket), Till |\n"),
    "reacted to by another": ((_EVENT, "link", _CONSUMERS, _BOOK), "| OrderPlaced | [Order](#order) | place | [Basket](#basket), Till, [Book](#book) |\n"),
    "reacted to by one less": ((_EVENT, "unlink", _CONSUMERS, _BASKET), "| OrderPlaced | [Order](#order) | place | Till |\n"),
    "reacted to by another instead": ((_EVENT, "relink", _CONSUMERS, _BASKET, _BOOK), "| OrderPlaced | [Order](#order) | place | [Book](#book), Till |\n"),
    "published by another": ((_EVENT, "move_under", _BASKET), "| OrderPlaced | [Basket](#basket) | place | Till |\n"),
    "taken out": ((_EVENT, "remove"), ""),
    "joined by another": ((_ORDER, "new_domain_event", "OrderCancelled", ["orderId: OrderId"]), f"{_ROW}| OrderCancelled | [Order](#order) |  | — |\n"),
    "published by an aggregate renamed": ((_ORDER, "rename", "Purchase"), "| OrderPlaced | [Purchase](#purchase) | place | [Basket](#basket), Till |\n"),
}


def _edited(event_map: str, edit: tuple, kind: type = DomainOnGraph) -> tuple[str, bool]:
    """The document, which ends with event_map, once edit is made, and whether the graph then holds what a read does."""
    return _edited_in(_ABOVE + event_map, edit, kind)


def _edited_in(document: str, edit: tuple, kind: type = DomainOnGraph) -> tuple[str, bool]:
    shop = kind(text=document)
    path, tool, *arguments = edit
    shop.edited(path, tool, *arguments)
    edited = shop.text, kind is DomainOpenedByNames or shop.held == shop.read_afresh
    shop.removed()
    return edited


with description("the event map of a domain document") as self:
    with context("written as the table of the tactics template"):
        with before.all:
            self.edited = {said: [_edited(_TABLE, edit, kind) for kind in (DomainOnGraph, DomainOpenedByNames)] for said, (edit, _row) in _EDITS.items()}

        with it("should keep its row of an event true through each edit of it, the operation and every other line as it was"):
            maps = {said: ["## Event map" + text.partition("## Event map")[2] for text, _ in edited] for said, edited in self.edited.items()}
            expect(maps).to(equal({said: [_TABLE.replace(_ROW, row)] * 2 for said, (_edit, row) in _EDITS.items()}))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect([said for said, edited in self.edited.items() if not all(held for _, held in edited)]).to(be_empty)

    with context("that names its aggregates in words"):
        with before.all:
            self.shop = DomainOnGraph(text=_ABOVE + _WORDS)
            edits = [edit for said, (edit, _row) in _EDITS.items() if said != "joined by another"]
            self.refused = [refusal_of(self.shop, *edit) for edit in [*edits, (_BASKET, "rename", "Cart")]]
            self.added, self.is_as_read = _edited(_WORDS, _EDITS["joined by another"][0])

        with it("should refuse each edit that would leave its line untrue, with the line to write in its place"):
            line = f".context/domain-model.md line {(_ABOVE + _WORDS).splitlines().index(_WORDS_ROW.strip()) + 1} names"
            linked = "Write that line as `| OrderPlaced | [Order](#order) | place | [Basket](#basket) |`"
            expect([(line in each, linked in each) for each in self.refused]).to(equal([(True, True)] * len(self.refused)))

        with it("should take an event added, whose own line is linked"):
            expect((self.added.endswith(f"{_WORDS_ROW}| OrderCancelled | [Order](#order) |  | — |\n"), self.is_as_read)).to(equal((True, True)))

    with context("that its document does not write"):
        with before.all:
            self.without = {said: _edited("", edit)[0] for said, (edit, _row) in _EDITS.items() if said in ("renamed", "taken out", "joined by another", "published by an aggregate renamed")}
            self.linked = _edited("", (_EVENT, "link", _CONSUMERS, _BOOK))
            self.refused = refusal_of(DomainOnGraph(text=_ABOVE), _EVENT, "unlink", _CONSUMERS, _BASKET)

        with it("should not be begun by an edit that names nobody who reacts"):
            expect([said for said, text in self.without.items() if "event map" in text.lower()]).to(be_empty)

        with it("should be begun by the first aggregate linked, with those the document already says react"):
            expect((self.linked[0].partition("## event map")[2].strip(), self.linked[1])).to(equal(("- OrderPlaced: emitted by [Order](#order); consumed by [Basket](#basket), [Book](#book)", True)))

        with it("should be named where an aggregate that only its list says reacts is unlinked"):
            expect(self.refused).to(contain("has no event map entry for OrderPlaced, and `consumes events:` of Basket names the event in words alone"))

    with context("beside an aggregate that lists its events above its cards"):
        with before.all:
            listed = "emits events:\n  - OrderPlaced\n\n"
            self.text, _ = _edited_in(_ABOVE.replace(listed, "", 1).replace("#### Order <<", f"{listed}#### Order <<", 1) + _TABLE, _EDITS["joined by another"][0])

        with it("should have an event added to that list, not below it"):
            expect(self.text).to(contain("emits events:\n  - OrderPlaced\n  - OrderCancelled\n\n#### Order <<"))
