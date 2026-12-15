"""A bounded context and an aggregate the domain model and the bounded-context map both head are one node of the graph,
so a node tool that renames or moves one writes the edit in both documents (card f508b2f9cc7d: bounded-context.rename
wrote only the domain model, aggregate.move_before only one of the two)."""

from expects import be_a, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext
from harness.graph.declared_kinds_spec_support import FileOnGraph
from harness.graph.graph import Graph
from harness.graph.node_rename import NodeNotRenamable
from harness.graph.persistent_node import OwnLinesNotWritten

_MODEL = ".context/domain-model.md"
_MAP = ".context/bounded-context-map.md"
_DOMAIN_MODEL = """# Domain Model

## Ordering | custom

### Order

#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId

### Basket

#### Basket <<Aggregate Root>> <<Entity>>

------
+ basketId: BasketId

## Catalogue | custom

### Book

#### Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
"""
_CONTEXT_MAP = """# Bounded Context Map

## Ordering | custom

Where orders are taken.

### Order

Order - what a customer asked for

### Basket

Basket - filled before an order

## Catalogue | custom

### Book

Book - a title on sale
"""
# The map heading Ordering twice, Order under the first section and Basket under the second: a read joins both to the
# one context, but no move of Basket before Order can be written in the map.
_SPLIT_MAP = _CONTEXT_MAP.replace("### Basket", "## Ordering | custom\n\n### Basket")
# The domain model heading Payment, which the map does not, and the map heading Refund and Shipping, which the domain
# model does not.
_WIDER_MODEL = _DOMAIN_MODEL.replace("## Catalogue", "### Payment\n\n#### Payment <<Aggregate Root>> <<Entity>>\n\n------\n+ paymentId: PaymentId\n\n## Catalogue")
_WIDER_MAP = _CONTEXT_MAP.replace("## Catalogue", "### Refund\n\nRefund - money given back\n\n## Catalogue") + "\n## Shipping | custom\n\n### Parcel\n\nParcel - sent to a customer\n"


class _BothDocuments(FileOnGraph):
    """The bookshop's domain model and its bounded-context map, read into a graph of their own."""

    def __init__(self, model: str = _DOMAIN_MODEL, context_map: str = _CONTEXT_MAP) -> None:
        self._map_text = context_map
        super().__init__("ddd", _MODEL, model)

    def _read(self):
        held = self.root / _MAP
        if not held.is_file():
            held.write_text(self._map_text, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["ddd"], [_MODEL, _MAP])
        return graph.practices.named("ddd")

    @property
    def context_map(self) -> str:
        return (self.root / _MAP).read_text(encoding="utf-8")

    def section(self, kind: type, path: str):
        return kind.from_graph_node(self.node(path), self.practice)

    def refused(self, edit) -> Exception | None:
        """What edit, a call of a node tool, was refused with, the graph as it held both documents before kept in
        ``held_before``; none when it was made."""
        self.held_before = self.held
        try:
            edit()
        except (OwnLinesNotWritten, NodeNotRenamable) as refusal:
            return refusal
        return None


def _moved(shop: _BothDocuments, path: str, before: str):
    """A call moving the aggregate at path before the one at before."""
    return lambda: shop.section(Aggregate, path).move_before(shop.section(Aggregate, before))


with description("a bounded context and an aggregate headed in both the domain model and the bounded-context map"):
    with context("with the bounded context renamed"):
        with before.all:
            self.shop = _BothDocuments()
            self.shop.section(BoundedContext, "ordering").rename("Sales")

        with after.all:
            self.shop.removed()

        with it("should write its new name in the domain model"):
            expect(self.shop.text).to(contain("## Sales | custom\n"))

        with it("should write its new name in the bounded-context map"):
            expect(self.shop.context_map).to(equal(_CONTEXT_MAP.replace("## Ordering | custom", "## Sales | custom")))

        with it("should leave the knowledge graph holding what a read of both documents gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with an aggregate moved before another"):
        with before.all:
            self.shop = _BothDocuments()
            self.shop.section(Aggregate, "ordering/basket").move_before(self.shop.section(Aggregate, "ordering/order"))

        with after.all:
            self.shop.removed()

        with it("should write it before the other in the domain model"):
            expect(self.shop.text.index("### Basket")).to(equal(self.shop.text.index("## Ordering | custom\n") + len("## Ordering | custom\n\n")))

        with it("should write it before the other in the bounded-context map"):
            expect(self.shop.context_map).to(contain("Where orders are taken.\n\n### Basket\n\nBasket - filled before an order\n\n### Order\n\nOrder - what a customer asked for\n\n## Catalogue"))

        with it("should leave the knowledge graph holding what a read of both documents gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with an aggregate moved before another the bounded-context map heads under a second section of their context"):
        with before.all:
            self.shop = _BothDocuments(context_map=_SPLIT_MAP)
            self.refusal = self.shop.refused(_moved(self.shop, "ordering/basket", "ordering/order"))

        with after.all:
            self.shop.removed()

        with it("should refuse the move"):
            expect(self.refusal).to(be_a(OwnLinesNotWritten))

        with it("should leave the domain model as it was"):
            expect(self.shop.text).to(equal(_DOMAIN_MODEL))

        with it("should leave the bounded-context map as it was"):
            expect(self.shop.context_map).to(equal(_SPLIT_MAP))

        with it("should leave the knowledge graph as it was"):
            expect(self.shop.held).to(equal(self.shop.held_before))

    with context("with a bounded context headed in the bounded-context map only renamed"):
        with before.all:
            self.shop = _BothDocuments(_WIDER_MODEL, _WIDER_MAP)
            self.shop.section(BoundedContext, "shipping").rename("Delivery")

        with after.all:
            self.shop.removed()

        with it("should write its new name in the bounded-context map"):
            expect(self.shop.context_map).to(equal(_WIDER_MAP.replace("## Shipping | custom", "## Delivery | custom")))

        with it("should leave the domain model as it was"):
            expect(self.shop.text).to(equal(_WIDER_MODEL))

        with it("should leave the knowledge graph holding what a read of both documents gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with an aggregate headed in the domain model only moved before another"):
        with before.all:
            self.shop = _BothDocuments(_WIDER_MODEL, _WIDER_MAP)
            _moved(self.shop, "ordering/payment", "ordering/order")()

        with after.all:
            self.shop.removed()

        with it("should write it before the other in the domain model"):
            expect(self.shop.text.index("### Payment")).to(equal(self.shop.text.index("## Ordering | custom\n") + len("## Ordering | custom\n\n")))

        with it("should leave the bounded-context map as it was"):
            expect(self.shop.context_map).to(equal(_WIDER_MAP))

        with it("should leave the knowledge graph holding what a read of both documents gives"):
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("with an aggregate moved before one no document heads with it"):
        with before.all:
            self.shop = _BothDocuments(_WIDER_MODEL, _WIDER_MAP)
            self.refusal = self.shop.refused(_moved(self.shop, "ordering/payment", "ordering/refund"))

        with after.all:
            self.shop.removed()

        with it("should refuse the move"):
            expect(self.refusal).to(be_a(OwnLinesNotWritten))

        with it("should leave both documents as they were"):
            expect((self.shop.text, self.shop.context_map)).to(equal((_WIDER_MODEL, _WIDER_MAP)))

        with it("should leave the knowledge graph as it was"):
            expect(self.shop.held).to(equal(self.shop.held_before))

    with context("with an aggregate moved before one of another context"):
        with before.all:
            self.shop = _BothDocuments()
            self.refusal = self.shop.refused(_moved(self.shop, "ordering/basket", "catalogue/book"))

        with after.all:
            self.shop.removed()

        with it("should refuse the move"):
            expect(self.refusal).to(be_a(OwnLinesNotWritten))

        with it("should leave both documents as they were"):
            expect((self.shop.text, self.shop.context_map)).to(equal((_DOMAIN_MODEL, _CONTEXT_MAP)))

        with it("should leave the knowledge graph as it was"):
            expect(self.shop.held).to(equal(self.shop.held_before))

    with context("with a bounded context renamed to a name the bounded-context map already has"):
        with before.all:
            self.shop = _BothDocuments(_WIDER_MODEL, _WIDER_MAP)
            self.refusal = self.shop.refused(lambda: self.shop.section(BoundedContext, "ordering").rename("Shipping"))

        with after.all:
            self.shop.removed()

        with it("should refuse the rename"):
            expect(self.refusal).to(be_a(NodeNotRenamable))

        with it("should leave both documents as they were"):
            expect((self.shop.text, self.shop.context_map)).to(equal((_WIDER_MODEL, _WIDER_MAP)))

        with it("should leave the knowledge graph as it was"):
            expect(self.shop.held).to(equal(self.shop.held_before))
