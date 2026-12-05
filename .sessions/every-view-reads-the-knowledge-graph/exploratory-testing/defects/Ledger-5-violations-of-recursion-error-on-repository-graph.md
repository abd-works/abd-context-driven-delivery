# Ledger-5: ticket.violations_of fails with RecursionError for every path once the session's graph holds the whole repository

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** the Files app file menu's Display violations (`ticket.violations_of`, commit c0de76efe); the sub-epic review-violations-in-graph-app has no story tests (coverage-themes.md, theme 5). No scenario covers a repository-sized graph.
- **Module and class:** `harness/graph/node_filter.py` the visitor's `visit(node, ancestors)` recurses once per level of `node.children` (line 288); reached from `space/kanban/ticket.py` `TicketWork._placed_in` -> `Graph.return_nodes({"paths": ...})` (graph.py 847) -> `node_filter.collect`.
- **Severity:** blocks work

## Steps

Sandbox clone of 834b670f4 (`C:\dev\_hardening\every-view\board\project`), own server on 48105, own CDD_HOME.

1. Validate stories-scenarios in session main so it has a report and the session graph holds the whole repository (`validate.validate {"guidance":"stories-scenarios"}`, called again while it answers "still running"; about 20 minutes). main now shows 376 violations.
2. `ticket.violations {"ticket":"main"}` works: 17 rules, 376 violations, 122 candidates.
3. `ticket.violations_of {"ticket":"main","path":"story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md"}` (a file with 34 of those violations).
4. Same with `story_tests/move-work-forward-on-session-board` (a folder), `README.md`, `pets/.context/story-map.md`, `no/such/file.md`.

## Expected

The rules broken in that file or folder (34 violations for the file in step 3), or an empty report for a path with none.

## Actual

Every call, about 2 s each: `RecursionError: maximum recursion depth exceeded`. `.sessions/main/session.err`:

```
space\kanban\ticket.py 1118 _placed_in
harness\graph\graph.py 847 return_nodes
harness\graph\node_filter.py 186 collect
harness\graph\node_filter.py 288 visit
  [Previous line repeated 969 more times]
...
harness\graph\graph.py 516 places / 470 file_language
harness\guidance\practice_formats.py 460 reading
RecursionError: maximum recursion depth exceeded
```

The graph has a parent-to-child chain deeper than Python's recursion limit (the visitor guards against cycles with `_seen` but not against depth), so the walk of `return_nodes` with `paths` cannot finish on this repository's graph. Display violations in the Files app, which calls this tool, fails for every file of the main session.

## Tier that should catch it

Heavy: the graph specs and `report_within_spec.py` use small graphs; nothing runs `return_nodes` with `paths` over a repository-sized graph. A unit example with a 1,500-node child chain would catch the recursion.

## Triage (Gauge, card d81edcc29f06)

- **Status:** confirmed. **Severity:** blocks work.
- **Reproduced** on a generated fixture rather than the 20-minute whole-repository validate: one class owning 2,000 operations, each invoking the next (`harness/graph/node_filter_spec.py`). `Filter.collect` raised the same `RecursionError` from `_FilterWalk.visit` (line 288, repeated 977 times). The chain is real in this repository's graph: an operation's `invokes` group holds the operation it calls, whose own group holds the next, so the explorer tree runs as deep as the longest call chain. `NodeTree.populate` already walks it with its own stack; the filter's walk did not.
- **Fix:** `_FilterWalk.visit` walks with its own stack of child iterators and one shared chain of ancestors, in the same depth-first order, each node once.
- **Test that holds it:** unit, `harness/graph/node_filter_spec.py` (collects the last of 2,000 chained operations by path, and every operation once by type). Heavy at full size, left for the end: `harness/graph/graph_build_heavy_spec.py` should call `return_nodes({"paths": [...]})` on the whole working copy's graph.
