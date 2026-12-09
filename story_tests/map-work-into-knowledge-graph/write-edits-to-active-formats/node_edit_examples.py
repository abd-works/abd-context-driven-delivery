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

+ append(change: NodeChange): NodeChange
- _write(change: NodeChange): None

## NodeChange <<Value Object>>

One edit to the model.

+ position: int
"""
DOMAIN_MODEL = ".context/domain-model.md"
# The bookshop's domain model, whose Ordering context holds the aggregate Order under its `### Order` heading.
DOMAIN_MODEL_TEXT = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ddd/model/_examples/trip/domain-model.md").read_text(encoding="utf-8")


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

UX_MAP = "ux/ux.json"
# The ordering UX map, whose first screen, Catalog, the examples rename Story Map, writing its `"name"` line.
UX_MAP_TEXT = (Path(__file__).resolve().parents[3] / "cdd_guidance/practices/ux/model/_examples/trip/ordering-ux-map.json").read_text(encoding="utf-8")
