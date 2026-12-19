# Speed near misses in the heavy run of 2026-12-19

Level 5, all within twice their budget, found by Runner at origin/graph-fixes 734953137:
- story_map_budgets_heavy_spec, this repository's story map with every format chosen: the change log kept 218,594 bytes against a 150,000 budget; a story rename answered in 0.389 s against 0.35 s; a story renamed twice in a row answered in 0.361 s against 0.35 s.
- explorer_trees_budget_heavy_spec: the "every practice" view took 1.05 s against 1 s.
- graph_build_heavy_spec: while several chats refresh one graph, a call answered in 3.03 s against 2 s. The whole file takes 481 s.
- keep-node-edit-in-change-log.story.server_heavy_spec: a batch of node edits on a 250-node scenarios file took 5.35 s against 5 s (dataset cdd-stories-250-node-scenarios-file).
Logs: scratchpad logs h3, h4, h6, h16 (UTF-16LE).
