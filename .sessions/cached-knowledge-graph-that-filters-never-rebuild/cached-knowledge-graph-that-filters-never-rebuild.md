# Cached knowledge graph that filters never rebuild

A format or filter change works from the graph already built and never rebuilds it; a file change re-reads only that file and re-links its edges.

Plan: harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md (b4b14fe11, branch ui-fixes-as-i-use-it). Today a format toggle takes 18-47 s and a one-file change 25 s; target under 0.5 s and under 3 s.

Differential spec harness/graph/graph_incremental_heavy_spec.py (482bb82bc) shows today's Graph.refresh equals a full build for only 4 of 17 edits. Fix refresh first, faults hit on every refresh: stories only in scenario files dropped; BDD spec subject flips; model-document nodes keep stale written_in. Then cross-file relinking: module facts on add/delete/rename, renamed class heading, renamed Python operation (model_written on 54 steps), renamed bounded context (4 edges lost), renamed TS file, fact order.

Then the plan's manifest with content hashes, loud fallback to a full build, change check (a git checkout is caught), whole graph with filters only, rules cut to those a change reaches, timings. Not built yet: the 30-edit random sequence and the same-findings validate check.

The person said: it can't introduce bugs.

## Folded in from "Cache the graph by content, answer scope and view as queries"

That backlog item (recommended 2026-11-16 in the file-manager chat) is merged here and deleted. CDR 0005 already covers its resident session graph, its refresh of only the changed files, and its re-running of only the rules a change reaches. These ideas from it are not in CDR 0005 yet; weigh each when the plan is approved, after the differential spec is green:

- **Filters answered from indexes, and the view remembered.** For each graph version, keep sets of node ids by path (with the ancestor closure of bea33125b), practice, type, violation, and relationship kind, so a filter is the intersection of those sets. Remember `explorer_trees`, `explorer_branch` and `graph_node_ranges` answers keyed by the graph version and the normalised filter, in a small least-recently-used cache. Send the version to the page as an ETag, so the Files app does not fetch again when only the view changed.
- **A parse cache keyed by git blob, on disk, shared across worktrees and lanes** (for example `~/.cdd/cache/parse/`). Key: path, git blob id (a content hash for a file not yet committed), and the practice reader's and format's version; value: the file's saved nodes and facts. It makes the first load of a session and a branch switch fast, since a file whose blob was read on any branch is not parsed again. It needs a CDR amending harness/graph's "no file-change detection" rule: a blob key asks git what a file is, and watches nothing.
- **Rule results cached by node fact checksum, rule, overlay set, and fidelity stage.** An overlay change then re-runs only that overlay's rules, where CDR 0005 rebuilds the whole graph on an overlay change, and a stage change re-runs only the rules that read the stage, such as conforms-to-schema. After a branch switch or pull, rules are reused for every node whose facts did not change.
- **A timing story test for each step**, such as "Toggling the Specification stage answers the graph view within 1 second on file-manager's files".
