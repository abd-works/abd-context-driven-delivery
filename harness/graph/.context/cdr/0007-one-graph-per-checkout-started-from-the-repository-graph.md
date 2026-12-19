# One graph per checkout, started from the repository's saved graph; a session is a filter of it, by three areas

**Status: decided by the person on 2026-12-14 (issue #224, card d1966d5d81a2); §1 changed on 2026-12-15 (card
23b4b00b0916) and again on 2026-12-16 (card 11adf1e4b698), which reverses the 2026-12-15 changes: see "One graph,
opened from its json" below.** Built: one graph per checkout, saved in `<checkout>/.sessions/main/graph.json` and opened
from it by every session working on the whole checkout; the session's three areas narrow what it sees. Decided on
2026-12-16 (card 0d38fec00410) and built (card 40207a047912, see "One graph in memory" below): the sessions of one
checkout hold its one graph in memory, not a copy each. Still to build: a session working in a folder of its own (`workpath`) as a
filter on the checkout's graph, and any limit on the rules that compare files.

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
check's graph then opened by names too, and a check read only the files whose kept findings no longer stood, with what they
used and what used them; every other file was reported from findings the checks kept in a file of their own beside the
session. So there was no whole graph to start from, and *SeedGraph*, *CheckoutMove*, *MovedRecords*, `FileKey.moved_to`
and the seed in `GraphReads.open_saved` were deleted, and stay deleted. A new ticket worktree or session whose checks had
kept nothing copied the main clone's main session's findings, so its first check of the repository read only the files
that differed. A file that differs from the main clone's in its line endings alone is read again: `FileKey.moved_to`
counted those as the same, for the 1,600 files of this repository git wrote with other endings in a new worktree, and
nothing does now. The kept findings and the copy from the main clone were themselves deleted the next day, below: the
checks now keep what they found on the nodes of the one graph.

**One graph, opened from its json, 2026-12-16 (card 11adf1e4b698).** The person, 2026-12-16: "the algorithm is ALWAYS
the same: you load a json if it exists; you compare the tree to the files required for the hierarchy; if files are
newer reload the hierarchy, if not use the json. A session with named folders / files is now a filter on the repo graph;
we don't create session specific graphs anymore." And: no `graph: true` option and no name-based fallback; validate
always loads the graph. This reverses both changes of 2026-12-15 above:

- **One graph per checkout, one file.** Every session working on the whole checkout saves its graph in the checkout's
  `.sessions/main/graph.json` (`Graph.saved_in`, set by `SessionGraph._saved_in`), the folder the places drawings were
  drawn at already share (*DrawnPlaces*), so each opens from the graph any of them saved. A session's change log and
  its drawings last drawn stay in its own work folder. A session working in a folder of its own (`workpath`) still has
  its graph rooted at that folder and saved in its work folder: making it a filter on the checkout's graph is still to
  build. Two sessions of one checkout each held the graph in memory until "One graph in memory" below, the last to
  save winning.
- **Opened the same way every time** (`GraphReads.open_names`): when the saved graph holds the practices chosen, on the
  same roots, with the same overlays, and keeps a manifest of the same graph key, it is held as saved; the files that
  hold the hierarchy (`PracticeReading.files_of_names`: the story map and thin slices, each module card, the domain
  documents and bounded-context maps, the UX maps) changed, added or gone since are read again, and the nodes of every
  other file changed since are forgotten and kept out of the manifest, so that file is read when a node of it is opened
  or a check names it. With no usable saved graph, the hierarchy files alone are read. A graph opened this way saves
  what it read, with the manifest of those files alone, so the next open reads nothing unchanged.
- **The checks run on that graph.** *WholeCheck* keeps no graph of its own and no `found.jsonl`: it reads into the one
  graph the files under its paths that no rule has judged as they are now, with what they use and what uses them, and
  runs the rules there. What the rules found stays on the nodes and is saved in `graph.json`; a graph opened from its
  saved file marks each node whose rules ran, by the rules made as they are now, so a restart shows what the last check
  found and reads no file again. *KeptFindings*, `found.jsonl` and `WholeCheck.starts_from_findings_of` are deleted: a
  new ticket worktree starts from no other checkout's findings, and its first check reads the files it checks.
- **Validate has one route.** `validate.validate` takes no `graph` parameter: it checks the checkout's graph at the
  paths it names, or at the folders its fidelities have written, narrowed to the session's areas. A rule that compares
  files (scope `all`) runs over what the graph holds: the files read for this check, with what they use and what uses
  them, and the nodes held as saved. It does not see a file the graph has not read, and the report counts those files
  (`files_left_said`).
- **Every file is read only at hardening or with Cross-file on** (the person, 2026-12-16: the rules that compare files
  run on the whole working copy only when the guidance panel's Cross-file switch is on, or at hardening). A validate at
  hardening, one that lists a fidelity of the Hardening stage or runs in a session whose guidance selection selects
  Hardening (as it does, before anyone chose, while the session's ticket stands there; `CheckedGraph._at_hardening`), and
  a file shown with Cross-file on (`SessionGraph.broken_over_all`), begin *EveryFileRead* (`WholeCheck.every_file_read`)
  and answer at once. It reads every file a practice reads that the graph has not read, 25 files a step, then runs every
  rule left not run a batch at a time (`GraphReads.run_rules_batch_not_yet_run`), on a thread of its own that gives way
  before each step to every call waiting for the graph's reads, so no call waits out the whole read, which took this
  repository about four minutes (card 23b4b00b0916). While it runs, a report and the file view say how far it is
  (`GraphReads.every_file_said`, after the files left); once it ended no file is left and the rules that compare files
  saw every one. A later start reads only what came or changed since. Any other check reads the files it names and
  those that bear on them, as above (card 66d34c3befd1).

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

### 3. One graph in memory per checkout, held by its sessions (card 0d38fec00410)

Decided 2026-12-16 from the person's words above ("we don't create session specific graphs anymore"). Until then each
session working on the whole checkout opened from the one `graph.json` but restored a graph of its own into memory: on
this repository a second session restored the whole saved graph again (57.6 MB at 29a502967), and its edits went to a
change log of its own, while the saved graph it shared recorded a position in whichever session's log saved it last.

- **The checkout holds the graph.** *Sessions*, one for each checkout, holds a *CheckoutGraph* (space/session): the
  checkout's one *Graph*, made once with the practices of the checkout's main session, which always exists and works
  on the checkout's top, and opened there by names. Every session working on the whole checkout holds that graph
  (`SessionGraph.graph`); a second session adds its own objects and its filter, never a graph. A session working in a
  folder of its own keeps a graph rooted there until that, too, is a filter.
- **What differs by session is asked of the calling session.** The graph keeps no session's choices. The practices
  switched on (*SwitchedOn*), the areas (*NarrowedBy*) and the formats chosen for each fidelity (*SessionOutputs*:
  each of the main session's practices asks it, `PracticeGuidance.outputs_asked_of`, so `fidelity.session_output`,
  and the practice's own `session_output`, `session` and `session_folders`, answer the calling session's own wherever
  they are read, the graph's and its nodes' formats, a ticket's chips, an action made for the practice and a
  validate's reports alike) are asked of the session the call being answered is for, else of the session that last
  asked for the graph, as a spec or a script asks in process, else of the main session. The session a call is for is
  the one it names, by `session` or by the ticket it acts on (`ToolCall.works_for`, `ToolCall.session_worked_for`),
  else its chat's open session. Every call the cdd server answers, a chat's or a page's, is the call being answered
  (`McpHost.answer_for_chat`); a tool reached in process outside one, as a spec reaches it, answers for the session that
  last asked, and a spec that stands for a page marks its call so. What reads one named session's outputs whatever session calls, such as the board's column of a
  ticket (*RequiredFidelity*), its reports (`ReportFile.from_output`) and its violation counts
  (`Ticket.rules_broken`, counted by `RulesCollection.violation_count_among`), holds that session's own output and never asks the shared practice;
  so does a session turning or reading its own rules (*SessionRulesChosen*), and its guidance selection makes it the
  session asked outside any call (`CheckoutGraph.asked_for`), the graph made or not. A view a session draws reads its own session's switches and areas
  (`SessionGraph.viewed`), whichever call asks for it. The overlays applied are those the sessions holding the graph
  chose, together, added to those laid already: an overlay stays laid while the graph lives, and a graph opened from its
  save keeps the overlays it was saved with when they hold every one asked (`Graph.keeps_saved_overlays`), since fewer
  sessions hold the graph just after a restart, and asking for exactly theirs threw the save away and read the whole
  working copy (card 9b39e3b56078).
- **Told to the sessions.** *CheckoutGraph* is the *WriteFailuresTold* and *MovesTold* of every graph of its checkout:
  a failure goes to the call's chat, else the checkout's chat, as before; a renamed or moved story is followed in the
  idea file of every session of the checkout, since each may name it.
- **One log beside the saved graph.** The graph's change log, its drawing stamps and its last drawings are kept in
  `.sessions/main` with `graph.json` (`Graph.kept_in` is `Graph.saved_in`), so the position a save records is a
  position of the log it is read with. As the graph is made, a session's log, stamps and last drawings kept in its own
  work folder are taken in: moved as they are when `.sessions/main` keeps none, the case of every ticket worktree, so
  every position, waiting file and edit left halfway stays as it was; when the main session keeps a log of its own,
  the session's is first taken back and written through the graph (*EditsLeftHalfway*, `graph.synch`) and removed once
  it keeps nothing still needed. One that still waits on a hand edit is kept where it is and the chat is told its file,
  so nothing CDD wrote is lost; making such a log's changes again is a Backlog case. As built (card 40207a047912), a
  log beside one `.sessions/main` already keeps is left where it is, unread, rather than synched and removed, and its
  chat is told when it waits on a hand edit or holds an edit left halfway; synching it through the graph is a Backlog
  case, since no worktree on 2026-12-16 kept two.
- **Let go per checkout.** The graph keeps when any session last asked for it; the idle sweep lets it go once none has
  in `IDLE_GRAPH_SECONDS`, writing what its file does not hold yet, and the next ask restores it from `graph.json`. A
  session's `forget` and `let_go_when_idle` never drop the graph another session holds.
- **Held to it.** `space/session/session_graph_memory_heavy_spec.py` (74251b17d): a second session of the same folder
  holds the same graph and adds under 20 MB; the graph let go and restored keeps under 5% of its objects and under
  150 MB once let go again.

## Why

- One graph is one truth: two graphs of one checkout disagree after the first edit, and an agent cannot tell which one
  a tool answered from.
- A filter costs nothing to change; a graph per session costs a whole read each time the session's scope changes.
- Starting a worktree from the repository's graph turns a read of every file into a read of the files that differ.
