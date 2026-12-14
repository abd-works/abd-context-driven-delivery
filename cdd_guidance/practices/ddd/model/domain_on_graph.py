"""Spec support for the edits of a domain model: one small bookshop that holds every fact DDD's node tools edit, read
into a knowledge graph of its own."""

from __future__ import annotations

from typing import Any

from harness.graph.declared_kinds_spec_support import FileOnGraph

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, DomainEvent
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, ContextMapping

DOCUMENT = ".context/domain-model.md"
CODE = "ordering/order/order.py"
# The file of each bounded context, which marks the folder its code is in and links the aggregates it holds.
_LINK = "../../.context/domain-model.md"
_CONTEXT_FILES = {
    "ordering/.context/bounded-context.md": f"# Ordering\n\nAggregates:\n- [Order]({_LINK}#order)\n- [Basket]({_LINK}#basket)\n",
    "catalogue/.context/bounded-context.md": f"# Catalogue\n\nAggregates:\n- [Book]({_LINK}#book)\n- [Shelf]({_LINK}#shelf)\n",
}
# Order is a root with a repository, a member of each kind, a factory, a specification, a service and an event; Book is
# in another context Order maps to; Basket and Shelf hold little, so a part can be moved to one and a root given.
BOOKSHOP = """# Domain Model

## Ordering | custom

Where a customer's orders are taken.

### Order

An order keeps its total.

#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId
+ << composition >> lines: OrderLine
+ << association >> payment: Payment
----
+ place(): OrderPlaced

#### OrderRepository <<Repository>>

------
+ << aggregation >> orders: Collection<Order>
----
+ load(orderId: OrderId): Order

#### OrderLine <<Value Object>>

------
+ title: Title

#### Payment <<Entity>>

------
+ amount: Money
+ paymentId: PaymentId
----
+ refund(): Money

#### OrderFactory <<Factory>>

------
----
+ create(title: Title): Order

#### BigOrder <<Specification>>

------
----
+ isSatisfiedBy(order: Order): boolean

#### Checkout <<Domain Service>>

------
----
+ checkOut(order: Order): void

#### OrderPlaced <<Domain Event>>

------
+ orderId: OrderId

Integrations:
  - → [Catalogue · Book](#book)
    pattern: customer-supplier
    crosses: the price

emits events:
  - OrderPlaced

### Basket

A basket is filled before an order.

#### Basket <<Aggregate Root>> <<Entity>>

------
+ basketId: BasketId
----
+ empty(): void

consumes events:
  - OrderPlaced

## Catalogue | custom

### Book

#### Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
+ price: Money
----
+ reprice(price: Money): void

### Shelf

A shelf keeps the books on sale.

## Event Map

- OrderPlaced: emitted by [Order](#order); consumed by [Basket](#basket)
"""
# The code that declares Order and its line, so an edit can be named by a class's code beside its card.
ORDER_PY = '''from __future__ import annotations

# === Ordering | custom · Order ===


@aggregate_root
@entity
class Order:
    """Module: Ordering | custom · Order"""

    orderId: OrderId

    def place(self) -> OrderPlaced:
        raise NotImplementedError


@value_object
class OrderLine:
    """Module: Ordering | custom · Order"""

    title: Title
'''
_KINDS: dict[str, type] = {"BoundedContext": BoundedContext, "Aggregate": Aggregate, "ContextMapping": ContextMapping, "DomainEvent": DomainEvent}


class DomainOnGraph(FileOnGraph):
    """The bookshop's domain model read into a graph of its own, with the code beside it when it is given."""

    def __init__(self, code: str = "", text: str = BOOKSHOP) -> None:
        self._code = code
        super().__init__("ddd", DOCUMENT, text)

    def _read(self) -> Any:
        if not self._code:
            return super()._read()
        from harness.graph.graph import Graph

        if not (self.root / CODE).is_file():
            for name, text in {CODE: self._code, **_CONTEXT_FILES}.items():
                (self.root / name).parent.mkdir(parents=True)
                (self.root / name).write_text(text, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering", "ddd"], [DOCUMENT, CODE, *_CONTEXT_FILES])
        return graph.practices.named("ddd")

    def tools_of(self, path: str) -> Any:
        """The node at path, of the kind whose tools edit it, named by the file it was read from."""
        node = self.node(path)
        if node is None:
            raise LookupError(f"no node at {path}; the graph holds {[each.path for each in self.practice.reading.in_graph.nodes()]}")
        return _KINDS.get(node.type, DomainClass).from_graph_node(node, self.practice)

    def edited(self, path: str, tool: str, *arguments: Any, **named: Any) -> None:
        getattr(self.tools_of(path), tool)(*arguments, **named)

