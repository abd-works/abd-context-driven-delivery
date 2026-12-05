# Ripple-4: The after-edit check of a deleted file leaves its nodes and every edge to them in the session's graph, and the next check reports violations on the deleted file

- **Title:** `session.check_changed_artifact` on a file just deleted answers `checked: []` without refreshing the graph, so the deleted file's class, operations and the edges other classes have to it stay in the session's graph; the next after-edit check of a neighbour validates against them and logs a violation at the deleted file's line.
- **Charter:** 3, the graph under file changes (card ca5ccd5d07ad). **Tester:** Ripple.
- **Story:** connect-sessions-across-channels-and-apps / check-work-in-generate / Check Graph Rules When An Artifact Changes; no scenario covers a delete. Theme 3 behaviour: "the session's graph refreshes after each edit, delete, rename and new file". Related, not the same: Ledger-7 (board keeps a deleted file's violations from the last report).
- **Module and class:** `space/session/validation/changed_artifact.py`, `ChangedArtifact._declaring`: `if not path.exists() ...: return []` returns before `_read_as_edited`, so a gone path is never refreshed. (`graph.refresh` with the same path drops it correctly.)
- **Severity:** wrong result (stale graph, stale edges, violations pointing at a file that no longer exists).

## Steps
1. Small project (`C:\dev\_hardening\every-view\graph-refresh\small`, git repo): `shop/cart.py` (class Cart with `add`, property `items`), `shop/order.py` (class Order, property `cart: Cart`, `submit` returns `self._cart.items`), `.context/story-map.md`.
2. Own server; `sessions.switch {"name":"small-graph","create":true}`; `session.toggle_guidance {"session":"small-graph","part":"stage","name":"implementation"}`; `session.check_changed_artifact` on `shop/order.py` (graph read).
3. Delete `shop/cart.py` on disk (as an agent's `rm` does).
4. `session.check_changed_artifact {"session":"small-graph","path":"shop/cart.py"}` -> `{"checked": [], "put_off": ""}`.
5. Edit a docstring in `shop/order.py`; `session.check_changed_artifact {"session":"small-graph","path":"shop/order.py"}`.
6. `graph.save_json` and read `.sessions/small-graph/graph.json`.

## Expected
The graph after step 4 holds what a fresh read holds: no Cart nodes, no edges from Order to Cart (as `graph.refresh {"paths":["shop/cart.py"]}` leaves it: 0 cart.py nodes, 0 edges, and `delete-unused-classes` instead). Theme 3: the graph refreshes after each delete.

## Actual
After steps 4 and 5 the saved graph still holds 5 nodes from `shop/cart.py` and the edges `Order association Cart`, `Order dependsOn Cart`, `Order.cart hasType Cart`, `Order.submit invokes Cart.items`. The step-5 validate line in session.log:

```
2026-12-04T18:04:33Z validate CleanEngineering code graph-rule missing-module-context shop/order.py:5 graph-rule delete-unused-operations shop/order.py:12 graph-rule delete-unused-operations shop/cart.py:10 graph-rule delete-unused-operations shop/order.py:15 ripple-small-1
```

`shop/cart.py:10` is a line of the deleted file. The stale state stays until something refreshes that path or reads the whole graph again.

Saved graphs: `C:\dev\_hardening\every-view\graph-refresh\tools\graph-before.json`, `...\tools\graph-after-delete-check.json`.

## Tier that should catch it
Unit: `changed_artifact` specs with a fake graph can assert a gone path is refreshed (dropped) before answering; the heavy `graph_incremental_heavy_spec` tests delete through `graph.refresh`, not through the after-edit check, so it does not see this.

## A rename does the same, and reports a duplication with the file's own old name
After restoring `shop/cart.py` and checking it: `mv shop/order.py shop/orders.py`, then `session.check_changed_artifact` on `shop/orders.py`, then on `shop/order.py` (`checked: []`). The graph holds both `OoadClass:shop/order.py:Order` and `OoadClass:shop/orders.py:Order`, and the check of the new name logs:

```
2026-12-04T18:05:05Z validate CleanEngineering code graph-rule missing-module-context shop/orders.py:5 graph-rule delete-unused-operations shop/order.py:12 graph-rule delete-unused-operations shop/orders.py:12 ... graph-rule eliminate-duplication shop/orders.py:15 ...
```

`eliminate-duplication` here compares the renamed file with its own old copy, which is gone; `shop/order.py:12` and `:15` are lines of a file that no longer exists.

## The Files app's own delete (session.delete_file) leaves the graph stale too
With the graph clean (`graph.refresh` of the old paths), `session.delete_file {"session":"small-graph","path":"shop/cart.py"}` answers `shop/cart.py` and removes the file, but `graph.save_json` (at once and 8 s later) still holds 6 nodes from `shop/cart.py` and the four edges from Order to Cart. So neither the delete tool nor the check after it drops the file from the session's graph.

## Triage (Gauge, card 0cd461d3ecf9)

- **Status:** confirmed. **Severity:** wrong result (stale graph, violations at a deleted file's lines).
- **Reproduced** on the seeded checkout-flow project (`space/kanban/changed_artifact_examples.py`): after a check read `.context/story-map.md`, the file was deleted and checked again; the session's graph still held its seven nodes (epics and stories). `session.delete_file` of the same file left the same seven nodes.
- **Cause:** `ChangedArtifact._declaring` answered `[]` for a gone path before `_read_as_edited`, and named the path for the refresh through `SessionFiles.from_root`, which refuses a path that is not there. `Session.delete_file` never touched the graph.
- **Fix:** a path under the session's roots is always read again first, gone or not (`SessionFiles.written_from_root` names it from the root without asking that it exist); a gone one is then checked by no fidelity. `Session.delete_file` runs the after-edit check on the path it deleted, so the graph drops it the same way (put off while another call changes the graph). A rename is the old path's check plus the new one's.
- **Test that holds it:** unit, `space/session/validation/changed_artifact_spec.py` "that names a file deleted since the session's graph read it" and "that follows the Files app's delete of a file the session's graph read". Heavy, left for the end: `harness/graph/graph_incremental_heavy_spec.py` should delete and rename through `session.check_changed_artifact`, not only through `graph.refresh`, on the worker build.
