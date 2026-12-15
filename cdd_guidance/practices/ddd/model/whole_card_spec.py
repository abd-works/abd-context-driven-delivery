"""What a person wrote on a block's card that no part of the block says: a note, a to-do list, a code block, words between
two members. The edit that takes the card out takes them too and names each in its answer, and the one that moves the
event to another aggregate takes them along (card 593fe059c14b)."""

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DOCUMENT, DomainOnGraph, DomainOpenedByNames
from harness.graph.rendered_over import RenderedOver

_EVENT, _SERVICE = "ordering/order/order-placed", "ordering/order/checkout"
_LAST = {_EVENT: "#### OrderPlaced <<Domain Event>>\n\n------\n+ orderId: OrderId\n", _SERVICE: "#### Checkout <<Domain Service>>\n\n------\n----\n+ checkOut(order: Order): void\n"}
_WORDS = {
    "a note": "\n  Ana: never twice.\n",
    "a quote": "\n> Ana: never twice.\n",
    "a to-do list": "\n- [ ] ask Ben\n- [x] ask Ana\n",
    "a code block": "\n```ts\n# no heading\nsend(order);\n```\n",
    "a table": "\n| when | who |\n|---|---|\n| now | Ana |\n",
    "words above its last member": "Ana: never twice.\n",
    "a note and a rule below it": "\nAna: never twice.\n\n---\n",
}
_INVARIANT = "\n**Invariants**\n\n- never twice\n"


def _with(path: str, words: str) -> str:
    """The card of the block at path with words on it, below its members or above its last one."""
    above, _plus, member = _LAST[path].rpartition("+ ")
    return f"{above}{words}+ {member}" if words == _WORDS["words above its last member"] else _LAST[path] + words


def _shop(path: str, words: str, kind: type = DomainOnGraph) -> DomainOnGraph:
    """The bookshop with words on the card of the block at path."""
    return kind(text=BOOKSHOP.replace(_LAST[path], _with(path, words), 1))


class _TakenOut:
    """What the removal of the block at path leaves in the document and answers, for each kind of words on its card."""

    def __init__(self, path: str) -> None:
        self.left, self.told_otherwise = [], []
        for kind in (DomainOnGraph, DomainOpenedByNames):
            plain = kind(text=BOOKSHOP)
            plain.edited(path, "remove")
            for said, words in {**_WORDS, "an invariant": _INVARIANT}.items():
                shop = _shop(path, words, kind)
                lines = shop.text.splitlines()
                answered = shop.edited(path, "remove")
                if shop.text.replace("\n---\n", "") != plain.text:
                    self.left.append((kind.__name__, said, shop.text))
                told = getattr(answered, "_edited", answered).told_with_answer.get("words_taken_out", [])
                own = [line for line in words.splitlines() if line.strip() and line.strip() not in ("```", "---")] if said != "an invariant" else []
                if told != [f"{DOCUMENT} line {lines.index(line) + 1}: {line.strip()}" for line in own]:
                    self.told_otherwise.append((kind.__name__, said, told))
                shop.removed()
            plain.removed()


with description("a block's card a person wrote on") as self:
    with context("taken out of the document"):
        with before.all:
            self.taken = [_TakenOut(_SERVICE), _TakenOut(_EVENT)]

        with it("should leave none of it behind"):
            expect([each for taken in self.taken for each in taken.left]).to(be_empty)

        with it("should have each line no part of the block says named in the answer"):
            expect([each for taken in self.taken for each in taken.told_otherwise]).to(be_empty)

    with context("of an event another aggregate publishes from then on"):
        with before.all:
            self.left_behind, self.unlike_a_read = [], []
            for said, words in _WORDS.items():
                shop = _shop(_EVENT, words)
                shop.edited(_EVENT, "move_under", "catalogue/book")
                below = shop.text.partition("### Book")[2].partition("### Shelf")[0]
                if _with(_EVENT, words).removesuffix("\n---\n") not in below:
                    self.left_behind.append((said, shop.text))
                if shop.held != shop.read_afresh:
                    self.unlike_a_read.append(said)
                shop.removed()

        with it("should go with it, each word as it was written"):
            expect(self.left_behind).to(be_empty)

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.unlike_a_read).to(be_empty)


with description("a line an edit changes that the file words otherwise") as self:
    with it("should be the one the refusal names"):
        rendered = ["# Order", "+ place(): void", "+ cancel(): void"]
        expect(RenderedOver(rendered, ["# Order", "two", "lines", "+ cancel(): void"]).not_held(["# Order", "+ cancel(): void"])).to(equal("+ place(): void"))
