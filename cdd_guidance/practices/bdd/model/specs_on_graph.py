"""SpecsOnGraph. Spec support for BDD's node tools: one small shop, whose cart spec is written in code and drawn by its
realization, whose basket spec is written in TypeScript and whose coupon spec only a realization writes, read into a
knowledge graph of its own with the classes and the scenarios the specs link to, so each edit is shown in every format
by one line of a table."""

from __future__ import annotations

from ast import literal_eval
from types import SimpleNamespace
from typing import Any

from harness.graph.declared_kinds_spec_support import FileOnGraph, _said
from harness.graph.graph import Graph

CART_SPEC = "shop/cart_spec.py"
CART_REALIZATION = ".context/cart-bdd-realization.md"
BASKET_SPEC = "shop/basket.spec.ts"
# A spec whose blocks stand one and two blank lines apart, as a person spaces a block under a comment of its own.
SHELF_SPEC = "shop/shelf_spec.py"
COUPON_REALIZATION = ".context/coupon-bdd-realization.md"
CODE = "shop/cart.py"
STORY_MAP = ".context/story-map.md"
SCENARIOS = "story_tests/sell-books/fill-cart/add_book_story.test.md"
# The scenario an `it` of the cart makes executable, and the class besides the one its describe's words name.
ADD_ONE = "[Add one book](#sell-books/fill-cart/add-book/add-one-book)"

FILES = {
    STORY_MAP: f'''\
# Story Map - Shop

# (E) Sell Books

## (E) Fill Cart

### (S) Customer --> [Add Book](../{SCENARIOS})
''',
    SCENARIOS: '''\
## Story: Add Book

### Behaviors

#### Scenario: Add one book

- **When** the customer adds a book
- **Then** the cart holds it
''',
    CODE: '''\
class Cart:
    def add(self, book: str) -> None:
        self.books = [book]


class Coupon:
    def apply(self) -> int:
        return 1
''',
    CART_SPEC: '''\
from expects import equal, expect
from mamba import before, context, description, it

from shop.cart import Cart


with description("a cart"):
    with before.each:
        self.cart = Cart()

    with context("that is empty"):
        with it("should hold no book"):
            pass  # BDD: SIGNATURE

    # A book is what a customer reads.
    with context("with a book added"):
        with before.each:
            self.cart.add("Dune")

        with it("should hold the book"):
            expect(self.cart.books).to(equal(["""Dune
by Herbert""", "Dune"][1:]))

        with it("should total one"):
            expect(len(self.cart.books)).to(equal(1))


with description("a till"):
    with it("should start closed"):
        pass  # BDD: SIGNATURE
''',
    CART_REALIZATION: '''\
# BDD Realization — cart

## behavior driven development:

<!-- spec: shop/cart_spec.py -->

### a cart

#### that is empty

```
it should hold no book
```

#### with a book added

```
-> Cart.add(book)
it should hold the book
```

```
it should total one
```

### a till

```
it should start closed
```
''',
    BASKET_SPEC: '''\
import { describe, it } from "vitest";
import { Basket } from "./basket";

describe("a basket", () => {
  describe("that is empty", () => {
    it("should hold no book", () => {
      // BDD: SIGNATURE
    });
  });

  describe("with a book added", () => {
    it("should hold the book", () => {
      expect(new Basket().books).toEqual([`Dune
by Herbert`]);
    });
  });
});
''',
    SHELF_SPEC: '''\
from mamba import context, description


with description("a shelf"):
    with context("that is empty"):
        pass

    with context("that is full"):
        pass


    # A shelf is tidy once every book stands upright.
    with context("that is tidy"):
        pass
''',
    COUPON_REALIZATION: '''\
# BDD Realization — coupon

## behavior driven development:

### a coupon

#### that is applied

```
-> Coupon.apply()
it should take one off
```

#### that is spent

```
it should take nothing off
```
''',
}


# The practices beside BDD whose nodes the shop's specs link to.
BESIDE = ("clean_engineering", "stories")
# The formats a session has on for each fidelity that writes the shop's specs.
_CHOSEN = {"realization": ["markdown"], "development": ["python", "typescript"]}


class SpecsOnGraph(FileOnGraph):
    """The shop's files read into a knowledge graph of their own, each format that writes a spec switched on, so an edit
    made through one file's tools is written in the others as a session writes it."""

    def __init__(self) -> None:
        self._beside = BESIDE
        super().__init__("bdd", CART_SPEC, FILES[CART_SPEC])

    def _read(self) -> Any:
        if not (self.root / CODE).exists():
            for file, text in FILES.items():
                (self.root / file).parent.mkdir(parents=True, exist_ok=True)
                (self.root / file).write_text(text, encoding="utf-8", newline="\n")
        graph = Graph()
        files = sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file())
        graph.load_files(str(self.root), [*self._beside, "bdd"], files)
        practice = graph.practices.named("bdd")
        for fidelity in practice.fidelities:
            fidelity.session_output = SimpleNamespace(chosen_formats=_CHOSEN.get(fidelity.name, []))
        return practice

    def named_by(self, kind: type, path: str, file: str) -> Any:
        """A node of kind standing on the graph's node at path, named by file, one of those it is written in."""
        return kind.from_graph_node(self.node(path), self.practice, file)

    def text_of(self, file: str) -> str:
        """file as it is now."""
        return (self.root / file).read_text(encoding="utf-8")

    @property
    def files(self) -> list[str]:
        """Every file and folder the shop has now, by its path."""
        return sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*"))

    def linked(self, path: str, relation: str) -> list[str]:
        """The path of each node the block at path leads to by relation."""
        in_graph = self.practice.reading.in_graph
        return [edge.child.path for edge in in_graph.edge_index.from_parent(relation, in_graph.node_at_path(path))]

    def names_held(self, path: str) -> list[str]:
        """The name of each block the node at path holds straight in it, in the order its file writes them."""
        in_graph = self.practice.reading.in_graph
        held = [edge.child for kind in ("descriptions", "contexts", "observations") for edge in in_graph.edge_index.from_parent(kind, in_graph.node_at_path(path))]
        return [node.name for node in sorted(held, key=lambda node: node.source.start_line)]

    @property
    def behind(self) -> list[str]:
        """What the graph holds that a read of the files as they are now does not, and what such a read holds that the
        graph does not: nothing once an edit left the graph as a read does."""
        held, read = ([_in_order(each) for each in _said(practice)] for practice in (self.practice, self._read()))
        return [f"- {each}" for each in held if each not in read] + [f"+ {each}" for each in read if each not in held]


# The facts the TDD supplement's overlay gives every spec once a read of any file ends, which no edit works out.
_OF_THE_OVERLAY = {"tier", "real_resources", "stubbed_boundaries", "subject", "heavy_examples"}


def _in_order(said: tuple) -> str:
    """said, a node or an edge the graph holds, with a node's facts in the order of their names, since an edit may give
    them in another than a read does."""
    if len(said) != 5:
        return str(said)
    facts = {name: value for name, value in literal_eval(said[-1]).items() if name not in _OF_THE_OVERLAY}
    return str((*said[:-1], sorted(facts.items())))
