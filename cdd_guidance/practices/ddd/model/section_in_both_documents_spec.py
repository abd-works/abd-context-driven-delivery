"""A bounded context and an aggregate the domain model and the bounded-context map both head are one node of the graph,
so a node tool that renames or moves one writes the edit in both documents (card f508b2f9cc7d: bounded-context.rename
wrote only the domain model, aggregate.move_before only one of the two)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext
from harness.graph.declared_kinds_spec_support import FileOnGraph
from harness.graph.graph import Graph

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


class _BothDocuments(FileOnGraph):
    """The bookshop's domain model and its bounded-context map, read into a graph of their own."""

    def __init__(self) -> None:
        super().__init__("ddd", _MODEL, _DOMAIN_MODEL)

    def _read(self):
        held = self.root / _MAP
        if not held.is_file():
            held.write_text(_CONTEXT_MAP, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["ddd"], [_MODEL, _MAP])
        return graph.practices.named("ddd")

    @property
    def context_map(self) -> str:
        return (self.root / _MAP).read_text(encoding="utf-8")

    def section(self, kind: type, path: str):
        return kind.from_graph_node(self.node(path), self.practice)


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
