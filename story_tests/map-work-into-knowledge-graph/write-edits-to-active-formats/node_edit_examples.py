"""The example files of the stories that write a node's edit to an active format: each practice's file, holding the
node the Agent renames, as a project keeps it. Seed state, written to a throwaway project before its server starts."""

from __future__ import annotations

from pathlib import Path

STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = """# (E) Sell Books
## (E) Fill Cart
### (S) Shopper --> Add Book
### (S) Shopper --> Remove Book
"""
CLASS_MODEL = "harness/graph/.context/change-log-persistence-model.md"
CLASS_MODEL_TEXT = """# Change Log Persistence Model

## ChangeLog

The session's record of every edit, see [ChangeLog](#changelog).

------
----
+ append(change: NodeChange): NodeChange
- _write(change: NodeChange): None

## NodeChange <<Value Object>>

One edit to the model.

------
+ position: int
"""
# The same class model with members on each card: ChangeLog's constructor, property and operation under the card's
# dividers, and NodeChange's card with no member yet, the last of the file.
CLASS_MEMBERS_MODEL_TEXT = """# Change Log Persistence Model

## ChangeLog

The session's record of every edit.

+ ChangeLog(file: Path)
------
+ last_position: int
----
+ append(change: NodeChange): NodeChange

## NodeChange <<Value Object>>

One edit to the model.
"""
DOMAIN_MODEL = ".context/domain-model.md"
# The bookshop's domain model, whose Ordering context holds the aggregate Order under its `### Order` heading.
DOMAIN_MODEL_TEXT = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ddd/model/_examples/trip/domain-model.md").read_text(encoding="utf-8")
# The same domain model with a second aggregate, Payment, under the Ordering context after Order, which a move puts
# before Order.
DOMAIN_MODEL_TWO_AGGREGATES_TEXT = DOMAIN_MODEL_TEXT.replace("## Catalog | custom", """### Payment

Taking the money for an order.

#### Payment <<Aggregate Root>> <<Entity>>

+ amount: int

## Catalog | custom""")


BOUNDED_CONTEXT_MAP = ".context/bounded-context-map.md"
# The bookshop's bounded context map, whose Ordering context holds the aggregate Order, its root line, its member and
# its integration with Catalog under its `### Order` heading.
BOUNDED_CONTEXT_MAP_TEXT = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ddd/model/_examples/trip/bounded-context-map.md").read_text(encoding="utf-8")


BDD_REALIZATION = ".context/change-log-bdd-realization.md"
# The realization of the change log's spec, the spec's source until it is written in code; its title names the spec.
BDD_REALIZATION_TEXT = """# BDD Realization — change log

Fidelity: realization

The spec tree of `harness/graph/change_log_spec.py`, each `it should` with the operations it calls. `->` is a call.

## behavior driven development:

<!-- spec: harness/graph/change_log_spec.py -->

### the change log a graph keeps its edits in

#### that an edit is appended

```
-> ChangeLog.append(change)
it should give the change the next position
```
"""

# The same realization with a second context, an edit withdrawn, after the first, which a move puts before it.
BDD_REALIZATION_TWO_CONTEXTS_TEXT = BDD_REALIZATION_TEXT + """
#### that an edit is withdrawn

```
-> ChangeLog.withdraw(change)
it should drop the change
```
"""

BDD_SPEC_CODE = "harness/graph/change_log_spec.py"
# The code of the spec the realization's spec comment names: its top describe writes the spec's name in a phrase.
BDD_SPEC_CODE_TEXT = """from expects import equal, expect
from mamba import describe, it

from harness.graph.change_log import ChangeLog


with describe("the change log a graph keeps its edits in"):
    with describe("that an edit is appended"):
        with it("should give the change the next position"):
            expect(ChangeLog().append(1)).to(equal(1))
"""

SCREEN_VIEW = "ordering/catalog/catalog.tsx"
# The view LERN makes the Catalog screen of, at `<aggregate>/<screen-slug>.tsx`, beside its aggregate's code.
SCREEN_VIEW_TEXT = """import { CatalogClient } from './catalog-client'

export function CatalogView({ client }: { client: CatalogClient }) {
  return <ul>{client.name}</ul>
}
"""
SCREEN_AGGREGATE = "ordering/catalog/catalog.ts"
SCREEN_AGGREGATE_TEXT = """export class Catalog {
  name = ''
}

export class CatalogRepository {
  load(): Catalog { return new Catalog() }
}
"""

UX_MAP = "ux/ux.json"
# The ordering UX map, whose first screen, Catalog, the examples rename Story Map, writing its `"name"` line.
UX_MAP_TEXT = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ux/model/_examples/trip/ordering-ux-map.json").read_text(encoding="utf-8")

STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.py"
# The story test of Add Book, at its story's path, which names its story in its block and the comment above it.
STORY_TEST_TEXT = '''from __future__ import annotations

from story_test import and_, given, scenario, story, then, when

# Epic: Sell Books
# Sub-epic: Fill Cart

# Story: Add Book
# Actor: Shopper
with story("Add Book"):
    with scenario("Add one book"):
        with when("the Shopper adds a book"):
            pass
        with then("the cart holds the book"):
            pass
'''

CLASS_CODE = "harness/graph/change_log.py"
# The code of the change log's classes, which declares ChangeLog on its own line.
CLASS_CODE_TEXT = '''"""The change log."""


class NodeChange:
    """One edit to the model."""

    def __init__(self, position: int) -> None:
        self.position = position


class ChangeLog:
    """The session's record of every edit."""

    def append(self, change: NodeChange) -> NodeChange:
        return self._write(change)

    def _write(self, change: NodeChange) -> NodeChange:
        return change
'''
CLASS_TS_CODE = "harness/graph/change-log.ts"
# The same change log's classes in TypeScript, which declares ChangeLog with its operations each on its own lines.
CLASS_TS_CODE_TEXT = """export class NodeChange {
  position: number = 0
}

export class ChangeLog {
  append(change: NodeChange): NodeChange {
    return this.write(change)
  }

  write(change: NodeChange): NodeChange {
    return change
  }
}
"""
CLASS_USER = "harness/graph/edited_graph.py"
# Code of another module that imports ChangeLog and creates one, the references the graph links to the class.
CLASS_USER_TEXT = '''"""A graph that keeps its edits."""

from harness.graph.change_log import ChangeLog


class EditedGraph:
    """A graph whose edits a change log keeps."""

    def __init__(self) -> None:
        self.changes = ChangeLog()

    def edited(self, change):
        return self.changes.append(change)
'''

BOUNDED_CONTEXT = "ordering/.context/bounded-context.md"
AGGREGATE_CODE = "ordering/order/order.py"
# The code of the bookshop's Order aggregate, in its bounded context's folder, as the tactics fidelity lays it out.
_BOOKSHOP = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ddd/model/_examples/trip/bookshop.py").read_text(encoding="utf-8")
AGGREGATE_CODE_TEXT = _BOOKSHOP[:_BOOKSHOP.index("# === Catalog")]
