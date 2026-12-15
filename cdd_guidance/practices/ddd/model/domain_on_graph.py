"""Spec support for the edits of a domain model: one small bookshop that holds every fact DDD's node tools edit, read
into a knowledge graph of its own."""

from __future__ import annotations

import html
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from harness.graph.refused_writes_spec_support import writes_refused
from harness.graph.declared_kinds_spec_support import FileOnGraph

from cdd_guidance.practices.clean_engineering.model.class_move import ClassNotMovable
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass, DomainEvent
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext, ContextMapping

DOCUMENT = ".context/domain-model.md"
CODE = "ordering/order/order.py"
BASKET_CODE = "ordering/basket/basket.py"
# The file of each bounded context, which marks the folder its code is in and links the aggregates it holds.
_LINK = "../../.context/domain-model.md"
CONTEXT_FILES = {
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

## Catalogue

### Book

#### Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
+ price: Money
----
+ reprice(price: Money): void

**BookRepository** «Repository»

------
+ << aggregation >> books: Collection<Book>
----
+ load(bookId: BookId): Book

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
# The code that declares Basket, in the folder that makes it an aggregate, so a block can move from one aggregate's code to
# another's.
BASKET_PY = '''from __future__ import annotations

# === Ordering | custom · Basket ===


@aggregate_root
@entity
class Basket:
    """Module: Ordering | custom · Basket"""

    basketId: BasketId

    def empty(self) -> None:
        raise NotImplementedError
'''
# The formats a session that writes both files chooses for each DDD fidelity: the domain model document for the model,
# and the code for tactics, as the tactics fidelity writes the blocks code declares.
BOTH_FILES = {"model": ["markdown"], "tactics": ["python"]}
_KINDS: dict[str, type] = {"BoundedContext": BoundedContext, "Aggregate": Aggregate, "ContextMapping": ContextMapping, "DomainEvent": DomainEvent}


class DomainOnGraph(FileOnGraph):
    """The bookshop's domain model read into a graph of its own, with the code of Order, and Basket's, beside it when given, written in the
    formats chosen for each fidelity, as a session chooses them, when they are given (``BOTH_FILES``), each bounded
    context's own file as context_files gives it."""

    def __init__(self, code: str = "", text: str = BOOKSHOP, formats: dict[str, list[str]] | None = None, basket_code: str = "", context_files: dict[str, str] | None = None, other_code: dict[str, str] | None = None) -> None:
        self._context_files = context_files or CONTEXT_FILES
        self._code = {file: written for file, written in {CODE: code, BASKET_CODE: basket_code, **(other_code or {})}.items() if written}
        self._formats = formats
        super().__init__("ddd", DOCUMENT, text)

    def _read(self) -> Any:
        practice = self._read_files()
        if self._formats is not None:
            for fidelity in practice.fidelities:
                fidelity.session_output = SimpleNamespace(chosen_formats=list(self._formats.get(fidelity.name, [])))
        return practice

    def _read_files(self) -> Any:
        if not self._code:
            return super()._read()
        from harness.graph.graph import Graph

        self._files_written()
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering", "ddd"], [DOCUMENT, *self.code_files, *self._context_files])
        return graph.practices.named("ddd")

    def _files_written(self) -> None:
        """Write the code and each bounded context's file beside the domain model, once."""
        if not any((self.root / name).is_file() for name in self._context_files):
            for name, text in {**self._code, **self._context_files}.items():
                (self.root / name).parent.mkdir(parents=True, exist_ok=True)
                (self.root / name).write_text(text, encoding="utf-8", newline="\n")

    @property
    def code_files(self) -> list[str]:
        """Each file of code in the shop now, by its path, wherever an edit moved it to."""
        return sorted(file.relative_to(self.root).as_posix() for file in self.root.rglob("*") if file.suffix in (".py", ".ts"))

    @property
    def code(self) -> str:
        """The code of Order as it is now."""
        return (self.root / CODE).read_text(encoding="utf-8")

    def tools_of(self, path: str) -> Any:
        """The node at path, of the kind whose tools edit it, named by the file it was read from."""
        node = self.node(path)
        if node is None:
            raise LookupError(f"no node at {path}; the graph holds {[each.path for each in self.practice.reading.in_graph.nodes()]}")
        return _KINDS.get(node.type, DomainClass).from_graph_node(node, self.practice)

    def edited(self, path: str, tool: str, *arguments: Any, **named: Any) -> Any:
        """The node tool answers, once the node at path is edited by it."""
        return getattr(self.tools_of(path), tool)(*arguments, **named)

    def failure_writing(self, file: str, path: str, tool: str, *arguments: Any) -> Exception | None:
        """What the edit fails with when the system refuses each write of file, as it does one another program holds
        open; None when the edit did not fail."""
        try:
            with writes_refused(self.root / file):
                self.edited(path, tool, *arguments)
        except Exception as failed:  # noqa: BLE001 - the spec asks which failure it is
            return failed
        return None

    @property
    def ids(self) -> list[tuple[str, str]]:
        """The graph id of each node the domain model gives, by its path."""
        return _ids(self.practice)

    @property
    def ids_read_afresh(self) -> list[tuple[str, str]]:
        """Those a graph that reads the files as they are now gives them."""
        return _ids(self._read())

    def texts(self) -> dict[str, str]:
        """The domain model, the code and each bounded context's file as they are now, by path."""
        return {file: (self.root / file).read_text(encoding="utf-8") for file in (DOCUMENT, *self.code_files, *self._context_files) if (self.root / file).is_file()}


def _ids(practice: Any) -> list[tuple[str, str]]:
    return sorted((node.path, node.node_id) for node in practice.reading.in_graph.nodes() if node.source is not None)


class DomainOpenedByNames(DomainOnGraph):
    """The bookshop with its code in a graph opened by names, as a session opens it: each code file is read once a tool
    names a node it holds, so an edit meets an aggregate whose code the graph has not read yet."""

    _is_opened = False

    def _read_files(self) -> Any:
        if self._is_opened:
            return super()._read_files()
        from harness.graph.graph import Graph
        from harness.guidance.guidance import PRACTICE_CATALOGUE

        self._files_written()
        graph = Graph(PRACTICE_CATALOGUE.create_all())
        graph.reads.open_names(self.root)
        return graph.practices.named("ddd")

    def tools_of(self, path: str) -> Any:
        self.practice.reading.graph.reads.open_path("ddd", path)
        return super().tools_of(path)

    def opened(self) -> DomainOpenedByNames:
        """This shop once its graph has read every file of it, so what it holds is told from a read of them all."""
        self._is_opened = True
        self.practice.reading.graph.reads.open_files([self.root / file for file in self.texts()])
        return self


class AggregateViewDrawn:
    """The aggregate view of a shop's domain model, the model fidelity's drawing, in draw.io and on a whiteboard, drawn
    from the model its graph holds."""

    def __init__(self, shop: DomainOnGraph) -> None:
        from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
        from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
        from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

        drawn = GraphDomainMap(shop.practice.reading).drawn([shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(drawn)


class EditedShop:
    """The bookshop once one tool edited the node at path, with what it answered, how long the edit took and its aggregate view drawn
    again from the model the graph then holds; with Order's code, Basket's and the formats chosen, when given."""

    def __init__(self, path: str, tool: str, *arguments: Any, code: str = "", formats: dict[str, list[str]] | None = None, basket_code: str = "") -> None:
        self.shop = DomainOnGraph(code=code, formats=formats, basket_code=basket_code)
        started = time.perf_counter()
        self.answered = self.shop.edited(path, tool, *arguments)
        self.took = time.perf_counter() - started
        self.drawn = AggregateViewDrawn(self.shop)


def refusal_of(shop: DomainOnGraph, path: str, tool: str, *arguments: Any) -> str:
    """What the edit answers as its refusal, once the document is checked to hold no line it wrote; empty when the edit
    was not refused."""
    before = shop.text
    try:
        shop.edited(path, tool, *arguments)
    except (ValueError, ClassNotMovable) as refused:
        return str(refused) if shop.text == before else f"refused, but wrote: {shop.text}"
    return ""
