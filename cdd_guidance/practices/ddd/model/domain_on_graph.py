"""Spec support for the edits of a domain model: one small bookshop that holds every fact DDD's node tools edit, read
into a knowledge graph of its own, and the case an edit is one line of, so a new fact is one more case."""

from __future__ import annotations

from typing import Any, NamedTuple

from harness.graph.declared_kinds_spec_support import FileOnGraph

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, DomainEvent
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, ContextMapping

DOCUMENT = ".context/domain-model.md"
CODE = "ordering/order.py"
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

        file = self.root / CODE
        if not file.is_file():
            file.parent.mkdir(parents=True)
            file.write_text(self._code, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering", "ddd"], [DOCUMENT, CODE])
        return graph.practices.named("ddd")

    def tools_of(self, path: str) -> Any:
        """The node at path, of the kind whose tools edit it, named by the file it was read from."""
        node = self.node(path)
        if node is None:
            raise LookupError(f"no node at {path}; the graph holds {[each.path for each in self.practice.reading.in_graph.nodes()]}")
        return _KINDS.get(node.type, DomainClass).from_graph_node(node, self.practice)

    def edited(self, path: str, tool: str, *arguments: Any, **named: Any) -> None:
        getattr(self.tools_of(path), tool)(*arguments, **named)


class Case(NamedTuple):
    """One edit of the bookshop: what it does, the tool on the node at path with its arguments, the lines the document
    then writes and those it writes no more."""

    says: str
    path: str
    tool: str
    arguments: tuple
    writes: tuple[str, ...] = ()
    writes_no_more: tuple[str, ...] = ()
