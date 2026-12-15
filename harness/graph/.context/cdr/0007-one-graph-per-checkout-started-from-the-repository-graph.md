# One graph per checkout, started from the repository's saved graph; a session is a filter of it, by three areas

**Status: decided by the person on 2026-12-14 (issue #224, card d1966d5d81a2); §1 changed on 2026-12-15 (card
23b4b00b0916).** Built: a new checkout's first check starts from what the main clone's main session's checks found
(`WholeCheck.starts_from_findings_of`). Still to build: the session's three areas in place of its roots, set when it opens
and confirmed with the person.

## The problem

A new ticket worktree's session holds no `graph.json` of its own, so its first node edit read the whole repository into
a new graph. On this repository that took more than ten minutes, with the graph worker past 1.5 GB, while the main
checkout's `.sessions/main/graph.json` (252 MB, saved the same day) held almost everything that read produced. The
person asked which is clearer for an agent: one graph per repository, filtered to what the session works on, or a graph
made for each session.

## Decision

### 1. One graph per checkout, never one made from scratch for a session

The person, 2026-12-14: "my brain is moving towards roots per repo not session; with session providing a filter". The
repository has one knowledge graph. A checkout on another branch is a different working copy, so it keeps its own graph,
but it starts from the repository's saved graph (the main clone's main session's `graph.json`), never from nothing:

- `SessionGraph._repository_graph` names that file as the *SeedGraph* of a session that works on its whole checkout.
- `GraphReads.open_saved(folder, seed)`: when the graph's own file is not there, it reads the seed a record at a time,
  moving it under its own checkout as it reads (*CheckoutMove*, *MovedRecords*). A saved graph names its checkout in few
  places: each practice's root and the manifest (its project and each practice's folder in the graph key). Every node
  names its file from its practice's root, so nothing else moves. The overlays stay as saved: each names the folder of a
  pattern the CDD code ships, the same for every checkout one server serves.
- It then saves the moved graph as its own file at once, so the first build in a worker names that file and the next
  open reads it.
- The next `current` finds every file's hash against the moved manifest (CDR 0005 §3: a manifest read from its record
  hashes every file) and reads again only those whose content differs, as git's diff between the two checkouts would
  name them, plus any uncommitted change on either side.
- A seed that cannot be used, keeps no manifest, was saved by another checkout than the main clone, or holds other
  practices, roots or overlays is not started from: the graph opens empty and is read whole, the reason logged. A
  pattern a project keeps in its own folder names the other checkout's folder, which this graph does not apply, so such
  a project's worktree is read whole once, saying why.

**Kept for the whole checks, 2026-12-15 (card 300fb6bcbc31).** A session's graph now opens by names and saves nothing, so
it starts from no other. The graph its whole checks read beside it (*WholeCheck*) was then saved, and the first one of a
new ticket worktree started from the one the main clone's main session saved, read whole otherwise.

**Changed the same day: the checks read by names, and start from what the main clone's checks found (card
23b4b00b0916).** The person, 2026-12-15: "why the f would i read every file", "kill all these multiple routes". The whole
check's graph now opens by names too, and a check reads only the files whose kept findings no longer stand, with what they
use and what uses them; every other file is reported from the findings the checks keep (*KeptFindings*,
`whole-check/found.jsonl`). So there is no whole graph to start from, and *SeedGraph*, *CheckoutMove*, *MovedRecords*,
`FileKey.moved_to` and the seed in `GraphReads.open_saved` are deleted. A new ticket worktree or session whose checks have
kept nothing copies the main clone's main session's `found.jsonl` (`SessionGraph._start_whole_check_of`,
`WholeCheck.starts_from_findings_of`): a file whose findings there stand in this checkout, by its content, is reported from
them unread, so its first check of the repository reads only the files that differ. A file that differs from the main
clone's in its line endings alone is read again: `FileKey.moved_to` counted those as the same, for the 1,600 files of this
repository git wrote with other endings in a new worktree, and nothing does now.

### 2. A session is a filter of the graph, by three areas, in place of its roots

The person, 2026-12-14: "session now has a filter property; remove all roots", with three lists of node paths, each
across every practice on (code packages and modules, epics, sub-epics, stories, scenarios, model nodes), which the
session edits as the work goes on:

1. **Primary area of change**: the new code, or the packages, stories and epics the work changes.
2. **Areas impacted**: the code and stories that use the primary area, which may need small changes and must be tested
   again (the nodes that link to the primary area).
3. **Areas depended on**: what the primary area's code needs to use (the nodes the primary area links to).

- They are kept in `session.json` as node paths, never names (`graph-identity.md`).
- When a session starts, the agent reads the repository's graph to work out the three areas before assuming any, sets
  them, and confirms them with the person. New work is added to the existing models, never to new empty ones.
- They narrow what the agent sees: the explorer, the instructions, generate's context, and validate's default reach.
  Rules and links still run on the whole graph, so a rename or a broken link outside the areas is still caught;
  validate reaches the whole repository with one switch.
- Every session root goes, with no legacy name kept (`coding.md`).

## Why

- One graph is one truth: two graphs of one checkout disagree after the first edit, and an agent cannot tell which one
  a tool answered from.
- A filter costs nothing to change; a graph per session costs a whole read each time the session's scope changes.
- Starting a worktree from the repository's graph turns a read of every file into a read of the files that differ.
