"""What a person wrote beside a domain event, and every other place its name is written: the edit of an event changes what
it is asked to and leaves every other word, or names in its answer the line it took a word out with and the line that
still writes the old name (card 2d127e8e9e13)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, DomainOnGraph

_EVENT, _BASKET, _RENAMED = "ordering/order/order-placed", "ordering/basket", "OrderSubmitted"
# Seed: the payload of the event with a person's words on it, on a line of their own and after a type.
_PLAIN_CARD = "#### OrderPlaced <<Domain Event>>\n\n------\n+ orderId: OrderId\n"
_KEPT = "+ orderId: OrderId // as the till prints it\n\t// never the number\n"
_AT = "+ at: Date - local time\n"
_CARD = _PLAIN_CARD.replace("+ orderId: OrderId\n", _KEPT + _AT)
_WITH_PAYLOAD = BOOKSHOP.replace(_PLAIN_CARD, _CARD)
# The entry of the event in the two lists that name it, with words beside the name, as a person may write it.
_ENTRIES = ("  - OrderPlaced: rarely", "  - OrderPlaced (rarely)", "  - OrderPlaced // rarely", "  - OrderPlaced — rarely", "  * OrderPlaced", "  <!-- ask Ana -->\n  - OrderPlaced")
# The domain model of another context, which names the event where it reacts to it.
_BILLING = "billing/.context/domain-model.md"
_BILLING_MODEL = "# Billing\n\n## Billing\n\n### Invoice\n\nconsumes events:\n  - OrderPlaced\n\n#### Invoice <<Aggregate Root>> <<Entity>>\n\n------\n+ source: OrderPlaced\n"
# An operation whose note stands under the call it makes, as the tactics template writes one.
_NOTE_BELOW = BOOKSHOP.replace("+ place(): OrderPlaced\n", "+ place(): OrderPlaced\n\t-> publisher.publish(OrderPlaced)\n\t// stock is held\n")


def _line(text: str, line: str) -> str:
    """line of text, the domain model, as an answer names it."""
    return f"{DOCUMENT} line {text.splitlines().index(line) + 1}: {line.strip()}"


class _Edited:
    """The bookshop whose domain model is text, once tool edits the event, and what it answers."""

    def __init__(self, text: str, tool: str, *arguments: object, other_code: dict[str, str] | None = None) -> None:
        shop = DomainOnGraph(text=text, other_code=other_code)
        answered = shop.edited(_EVENT, tool, *arguments)
        self.text, self.name, self.words_taken_out, self.mentions_left = shop.text, answered.name, answered.words_taken_out, answered.mentions_left
        shop.removed()


with description("the words a person wrote beside a domain event") as self:
    with context("whose payload has a note on a property"):
        with before.all:
            self.added, self.retyped, self.taken_off = (_Edited(_WITH_PAYLOAD, "set_payload", payload) for payload in (["orderId: OrderId", "at: Date", "total: Money"], ["orderId: OrderNumber", "at: Date"], ["at: Date"]))
            self.removed = _Edited(_WITH_PAYLOAD, "remove")

        with it("should stay with each property the event still carries once another is added"):
            expect(self.added.text).to(equal(_WITH_PAYLOAD.replace(_AT, f"{_AT}+ total: Money\n")))

        with it("should stay with a property given another type"):
            expect(self.retyped.text).to(equal(_WITH_PAYLOAD.replace(_KEPT, _KEPT.replace(": OrderId", ": OrderNumber"))))

        with it("should be named in the answer when their property is taken off"):
            expect(self.taken_off.words_taken_out).to(equal([_line(_WITH_PAYLOAD, line) for line in _KEPT.splitlines()]))

        with it("should be named in the answer when the event is removed"):
            expect(self.removed.words_taken_out).to(equal([_line(_WITH_PAYLOAD, line) for line in (_KEPT + _AT).splitlines()]))

    with context("in the lists of events an aggregate writes"):
        with before.all:
            self.written = [BOOKSHOP.replace("  - OrderPlaced", entry) for entry in _ENTRIES]
            self.renamed = [_Edited(text, "rename", _RENAMED).text for text in self.written]
            self.unlinked = [_Edited(text, "unlink", "consumers", _BASKET) for text in self.written]

        with it("should stay beside the event's new name once it is renamed"):
            expect(self.renamed).to(equal([text.replace("OrderPlaced", _RENAMED) for text in self.written]))

        with it("should go with the entry of an aggregate that reacts to it no more, named in the answer"):
            still = [each.text for each in self.unlinked if "OrderPlaced" in each.text.partition("### Basket")[2].partition("## Catalogue")[0]]
            expect((still, [bool(each.words_taken_out) for each in self.unlinked])).to(equal(([], ["rarely" in text for text in self.written])))

    with context("under an operation that publishes it"):
        with before.all:
            self.below = _Edited(_NOTE_BELOW, "rename", _RENAMED)

        with it("should stay below the call it makes once the event is renamed"):
            expect(self.below.text).to(equal(_NOTE_BELOW.replace("OrderPlaced", _RENAMED)))


with description("the name of a domain event another domain model writes too") as self:
    with before.all:
        self.renamed, self.removed = _Edited(BOOKSHOP, "rename", _RENAMED, other_code={_BILLING: _BILLING_MODEL}), _Edited(BOOKSHOP, "remove", other_code={_BILLING: _BILLING_MODEL})

    with it("should be the new one in the answer once the event is renamed"):
        expect(self.renamed.name).to(equal(_RENAMED))

    with it("should have each line that writes it there named in the answer once the event is renamed"):
        expect(self.renamed.mentions_left).to(equal([f"{_BILLING} lines 8, 13: - OrderPlaced"]))

    with it("should have each type that still writes it named in the answer once the event is removed"):
        expect(self.removed.mentions_left).to(equal([_line(self.removed.text, "+ place(): OrderPlaced"), f"{_BILLING} lines 8, 13: - OrderPlaced"]))
