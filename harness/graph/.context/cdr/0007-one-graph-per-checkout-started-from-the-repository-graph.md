# One graph per checkout, started from the repository's saved graph; a session is a filter of it, by three areas

**Status: decided by the person on 2026-12-14 (issue #224, card d1966d5d81a2).** Built: a checkout's graph started from
the repository's saved graph (*SeedGraph*, *CheckoutMove*, `GraphReads.open_saved`). Still to build: the session's three
areas in place of its roots, set when it opens and confirmed with the person.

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
it starts from no other. The graph its whole checks read beside it (*WholeCheck*) is saved, and the first one of a new
ticket worktree or session starts from the one the main clone's main session saved
(`SessionGraph._start_whole_check_of`, `WholeCheck.starts_from`). So *SeedGraph* and `GraphReads.open_saved` stay when the
graph's worker code is deleted: without them each new worktree's first validate reads the whole repository again, about
four minutes here. A file that differs from the other checkout's in its line endings alone, as git writes them in a new
worktree on Windows, counts as the same (`FileKey.moved_to`): 1,600 files of this repository did, which had the whole read
again all the same.

Measured on a scratch worktree of this repository (in one process, throwaway `CDD_HOME`): opening from the seed and
saving it took 6.2 s, against a whole read of the repository.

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
