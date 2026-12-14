# What the cdd server and its graph workers hold in memory — 2026-12-13

Card bb9f39384f6b, robot Memory. No code was changed for this breakdown.

**Short answer.** The "6.6 GB" is three copies of one graph. The main session and two sessions whose worktrees are gone
(`comment-on-violations-and-tickets-from-the-board`, `story-explorer-class-boxes-docked-below-with-examples`) all work
on the main checkout, and each keeps a graph of it in the server (about 1 GB each) and in a kept graph worker of its own
(1.6 GB each, the main one 4.4 GB). Counted in private bytes (memory the process holds, in RAM or the page file), the
live server and its three workers hold 10.9 GB now, and a second cdd server on `~/.cdd/dev` holds 1.6 GB more. A graph
restored from its saved file is about 0.96 GB, and a worker needs about 10 s to start and restore one before it answers
its first order.

## How it was measured

- **Free space was 1.64 GB at the start, under the 2 GB floor,** so no copy of the repository and no throwaway server
  was made. The live processes were read from Windows only (private bytes, working set, command lines); nothing was
  attached to them.
- The graph's own costs were measured in a Python process of its own, with nothing else in it, that read the main
  session's saved graph (`.sessions/main/graph.json`, 256 MB) where it lies, restored it the way a worker does, and
  wrote nothing to disk. Each figure is one run; runs vary by about 10 %.
- Memory by practice, node type and format is each node's and edge's own objects summed (their facts, source, tree
  place, rule objects), each object counted once. That sum (533 MB) is less than the 913 MB the process grew by: the
  rest is the indexes each practice keeps (by path, by file, the edge index's pairs and parents) and the memory
  Python keeps after decoding the 256 MB file, which it does not give back.
- **Not measured:** the memory after a few minutes of node edits (edits write files, which needs a copy), what inside
  the main worker makes it 4.4 GB, the server's view caches live, and the time a stopped worker's first refresh takes
  to write its answer. Each needs a copy on a disk with room; it is queued.

## 1. What a graph worker costs to start

A graph worker (`python -m harness.graph.graph_worker --kept`) starts empty. On its first order it reads the graph the
order names, restores it, then carries the order out. Measured on the main session's saved graph:

| Step | Time | Private bytes after |
|---|---|---|
| Start the Python process | 0.06-0.09 s | 16 MB |
| Import the worker (`harness.graph.graph_worker`) | 0.3 s | 32 MB |
| Import the practices and patterns the order names | 0.3 s | 48 MB (701 modules) |
| Read and decode the saved graph, 256 MB of JSON | **4.5 s** | **1,049 MB at its peak** |
| Make an empty graph of every practice | 0.45 s | |
| Restore the graph from it (Clean Engineering 1.5 s, BDD 0.5 s, Stories 0.35 s, DDD and UX 0.02 s each) | **2.6-2.9 s** | 1,106 MB |
| Keep the answer it was sent, so the next refresh answers only what changed (*AnsweredGraph*) | 1.2 s | **1,115 MB** |
| **Ready to carry out the order** | **about 9.5-10 s** | **about 1.1 GB** |

What the first order then waits on top of that, from earlier measurements (`staged-loading-analysis.md`):

- **Cold caches.** A check of one file takes 2.7-3.1 s as the first after a start, 0.5 s after. A server start warms
  its worker by reading each practice's newest file again, 21-24 s in the background.
- **A refresh's whole answer.** A new worker that carries out a refresh writes the whole graph, 256 MB, beside the
  changes (`KeptGraph._built_anew`). Not timed here, for lack of disk.
- **The graph the order starts from.** The order names the saved file when it holds what the graph holds. When edits
  since are not saved yet, the server writes the whole graph for the order first, which held the server's turn for
  seconds (#217). Saving before a worker is stopped avoids this.

So a worker stopped when idle costs its next order about 10 s, plus about 3 s of cold caches. Against that, it frees
1.1-4.4 GB while nobody uses it. **An idle time of 10 minutes** pays the 10 s at most once every 10 minutes of quiet,
and frees the memory of every session not worked in (card c890c6a84557).

## 2. What each process holds now, biggest first

Live at 18:16, private bytes from Windows. Working sets are small (100-250 MB each) because Windows has moved most of
each process to the page file; the private bytes are what each process holds.

| Process | Private | Started | Why it exists | What could be dropped or shared |
|---|---|---|---|---|
| Main session's kept graph worker, pid 61956 | **4,384 MB** | 17:53:30, 17 s after the server | carries out the main session's builds (refreshes, checks, rule runs) outside the server, so the server answers other chats meanwhile, and keeps its graph between orders | a restored worker is 1.1 GB; the other 3.3 GB is what its orders left (warmed caches, objects frozen out of the collector until its next whole collection, the refreshed graph's parsed nodes). Not measured inside: queued |
| cdd server, pid 2892 (port 47800) | **3,315 MB** | 17:53:13 | answers every chat; holds a graph for each session a chat asked for | three graphs of one folder, about 1 GB each: one graph per folder saves about 2 GB |
| Kept graph worker, pid 14876 | 1,628 MB | 18:02:15 | the worker of the graph of `comment-on-violations-and-tickets-from-the-board` or `story-explorer-class-boxes-docked-below-with-examples` (both saved their graphs at 18:05-18:06); their worktrees are gone, so both read the main checkout | the whole process, shared with the main session's worker |
| Kept graph worker, pid 50576 | 1,599 MB | 18:02:33 | the other of those two sessions | the whole process |
| Kept graph worker under `~/.cdd/dev`, pid 57260 | 1,088 MB | 14:17 | worker of a second cdd server on port 47801, home `~/.cdd/dev` | ask whether that server is still needed |
| cdd server on `~/.cdd/dev`, pid 61236 (port 47801) | 553 MB | 14:17 | a second cdd server, the dev home's | as above |
| Hook daemon, pid 25504 | 63 MB | 18:12 | answers Claude Code's hooks | none |
| Front doors (47800, 47801) | 29 MB, 18 MB | | keep each port answering across server restarts | none |
| **All of them** | **about 12.7 GB** | | | |

**Workers per session and per folder.** Each session's graph (`SessionGraph`) makes one *Graph*, and each *Graph* makes
one kept worker (`GraphBuild._worker`), started on its first build. A viewer's one-file graph (`DocumentGraph`) has one
too, while a viewer reads a file alone. So there is one worker per session in use, not per folder: three now, all on
the same folder. A session's graph and worker are let go of after 30 minutes nobody asks for it
(`IDLE_GRAPH_SECONDS`), checked at most once a minute and only when another session is asked for; the main session is
asked for all the time, so its worker never stops.

## 3. What one graph holds, by practice, node type and format, biggest first

The main session's graph restored: 105,146 nodes, 446,501 edges, 13,665 findings, 230,569 rule objects, 3.1 million
objects the collector tracks. Megabytes are the nodes' and edges' own objects (see How it was measured).

| Practice | Format read | Nodes | Edges | MB | What the biggest part is |
|---|---|---|---|---|---|
| Clean Engineering | Python | 49,496 | 239,330 | **295** | operations (16,778 nodes, 115 MB) and the calls leaving them (145,098 edges, 50 MB); classes 39 MB; parameters 31 MB; properties 26 MB |
| BDD | Python | 23,878 | 121,630 | 76 | observations (14,609, 28 MB) and their calls into code (98,381 edges, 23 MB) |
| Stories | Markdown | 12,584 | 30,133 | 59 | steps (Then 16 MB, Given 10 MB, When 8 MB), scenarios 6.5 MB, stories 5.3 MB |
| Clean Engineering | TypeScript | 7,888 | 20,032 | 39 | operations 20 MB |
| Stories | Python (story tests) | 2,869 | 6,811 | 22 | the story tests' scenarios and steps |
| Clean Engineering | Markdown (model documents) | 2,918 | 6,145 | 15 | designed classes, operations and properties |
| Clean Engineering | module and package cards | 355 | 7,263 | 7 | |
| BDD | TypeScript | 2,474 | 6,971 | 7 | |
| Clean Engineering | JavaScript | 986 | 2,160 | 5 | |
| Stories | TypeScript (story tests) | 557 | 738 | 3.5 | |
| UX | JSON (`ux.json`) | 458 | 2,030 | 2.6 | |
| DDD | Markdown | 526 | 1,500 | 2 | |
| **Nodes and edges** | | **105,146** | **446,501** | **533** | |
| Indexes and memory kept after decoding | | | | about 380 | |
| **The restored graph** | | | | **about 913** | |

By practice, each restored alone in a process of its own (which also keeps about 65 MB left from decoding the file):
Clean Engineering 640 MB, BDD 212 MB, Stories 173 MB, UX and DDD about 70 MB each, nearly all of it that leftover.

**What a node costs.** About 5 KB a node with its share of edges, indexes not counted (8.7 KB with them); about 10 KB
for an operation in Python with the calls leaving it (its facts: its signature, its body's calls, its measures, its
line range), 4.3 KB for a step. An edge is about 350 bytes. Restoring takes about 25 microseconds a node; decoding the file to restore it takes 45.

**Rule objects.** 230,569 rule objects (`GraphRule`) for 10,055 nodes, made at restore for every node that has a
finding, one per rule of its type; views that read a node's rules make more (fixed since `staged-loading-analysis.md`
for the explorer). 13,665 findings, each with where it was found.

**Practices switched off are held too.** The main session switches on only Stories and Clean Engineering, yet its graph
holds BDD (83 MB of nodes and edges, 212 MB restored alone), DDD and UX: the session's graph is one graph of every
practice, switched on or off, so switching never reads it again (`SessionGraph`). Clean Engineering's proving-test
rules read BDD's calls, so BDD cannot simply be left out.

## 4. Formats: why more than one form is in memory

The person asked: *why are we loading more than one format at a time?*

**The graph reads one form of each fidelity.** No node comes from a drawing: the graph holds no drawio and no whiteboard
nodes at all. Each fidelity's nodes are read from its leading form, and every other form is drawn from them:

| Practice | Fidelity | Formats switched on for this repository | Read into the graph from | Drawn from the graph, not read |
|---|---|---|---|---|
| Stories | story map | markdown, drawio, whiteboard | `.context/story-map.md` | `story-map.drawio`, `story-map.whiteboard`, the thin slice's |
| Stories | scenarios | markdown, python | each `*_story.test.md` | |
| Stories | acceptance tests | python | each story test in code | |
| Clean Engineering | modules | markdown, drawio, whiteboard | module cards | `modules.drawio`, `modules.whiteboard` |
| Clean Engineering | model | drawio, whiteboard, markdown, python | model documents (markdown) | class diagrams |
| Clean Engineering | code | python | Python, TypeScript and JavaScript files | |
| DDD, BDD, UX | switched off | | read anyway (above) | |

**Python and TypeScript are different files, not two forms of one node.** Of 3,454 classes, 189 are in model
documents and 3,265 in code; 64 classes of a model document have a class of the same name in code. A model document is
the model fidelity, the code the code fidelity: a design and what was built, two nodes joined by an edge (about 650
edges join a model document's node to code), not one node kept twice. Likewise 606 scenarios are read from story tests
in code, 247 of them with a scenario of the same name in the same story's markdown: the acceptance-tests fidelity
beside the scenarios fidelity, joined by 146 edges. Together these "second forms" are about 37 MB (Clean Engineering's
model documents 15 MB, story tests 25 MB), each a fidelity the session has switched on.

**What is kept in a second form, and whether it needs to be:**

| Second form kept in memory | Where | Size | Needed whole and kept? |
|---|---|---|---|
| The worker's last answer, as saved-graph records (*AnsweredGraph*) | every kept worker | about 150 MB beyond the graph (the records share the nodes' facts) | Kept so a refresh answers only what changed instead of writing and comparing the whole graph (card 2f5349326f11: 1.1 s of a 2.1 s check). Worth it while the worker works; gone when an idle worker stops |
| The saved graph decoded whole, while a graph is opened or a worker restores | server and worker, for seconds | about 1 GB at its peak | Not whole: the file could be read practice by practice, so the peak is one practice's. Queued |
| The last render of each drawing (*RendersKept*), and the ids before an edit (*DrawnBefore*) | server, per graph | at most the drawings' own text, 6 MB on disk for all 188 drawings in the repository (the story map's drawio 0.65 MB, whiteboard 0.25 MB) | Kept so a rename does not render each drawing twice (card 2f5349326f11: a third of a rename). Small; could be read from disk at the next edit after an idle time, which would save little |
| The text of each file a node edit wrote (*FileTexts*) | server, per graph | only files edited since the start: none in the measured restore | Kept so the next edit writes its lines without reading the file, and a hand edit is caught. Small |
| The worker's parsed graph after a refresh (nodes parsed in the process keep facts on fields of their own, and file text) | each worker after its orders | earlier: a graph read whole in a process is 1.68 GB, 176 MB of it second copies of files' text | Part of why workers grow past 1.1 GB; queued with the main worker's 4.4 GB |

**Use cases that need two forms at once:**

| Use case | What it needs | Whole and kept, or read when it runs? |
|---|---|---|
| Write an edit to every switched-on format | the node in the graph, and each drawing's text to write its cells into | the drawing is read when the edit runs (*FileTexts* keeps it after); the last render (*RendersKept*) only saves rendering again. Could be read from disk and let go after |
| Align formats (`format-alignment`) | each format's nodes, compared by identity | read when it runs, as a document graph of its own (*DocumentGraph*); let go when the session makes another |
| Render one form from another | the graph's model of the file | from the graph; nothing else kept but the render's text |
| Check a hand edit of a drawing | the drawing's text as kept, and as it is now | the kept text is what tells a hand edit from the graph's own write, so it must be kept for files the graph writes |

So nothing holds a whole second copy of the model in another format. The memory goes to one graph per session instead
of per folder, to a worker for each such graph, and to the decoding peak.

## 5. Fixes queued

Each was queued for the robot whose theme owns the code (see the report to the lead for the card ids):

1. **One graph and one kept worker per folder, not per session.** Three sessions on the main checkout hold three
   graphs in the server and three workers. Saves about 2 GB in the server and 3.2 GB of workers now. (Graph robot; the
   finding first recorded in card e7b35642083b.)
2. **Stop a graph worker after 10 minutes with no order** (card c890c6a84557, this robot's next card).
3. **Find what makes the main worker 4.4 GB** when a restored one is 1.1 GB: measure on a copy, once the disk has
   room, the worker after its warm and after a few minutes of node edits, by object type. (Graph robot.)
4. **Restore the saved graph practice by practice**, so opening a graph or starting a worker peaks at one practice's
   records, not 1 GB of decoded JSON. (Graph robot.)
5. **A disk that fills kills the graph's catch-up thread.** The live server's log, 18:08: the background save of the
   main session's graph failed with `OSError: [Errno 28] No space left on device`, and the thread that reads put-off
   files (`put-off-reads`) ended with it, so the server reads no put-off file again until it restarts. Each of the three
   sessions saves its own 250 MB copy of the same folder's graph. (Graph robot.)
6. **The second cdd server on `~/.cdd/dev`** (port 47801, since 14:17) holds 1.6 GB: for the lead to ask the person
   whether it is still in use.

## Scratch scripts

The measurements ran from the chat's scratchpad (`mem/measure.py`: the worker's start steps, a practice restored alone
or the whole graph by node type and format; `mem/forms.py`: the nodes read in more than one form), removed when the
card ended.

# What makes a kept graph worker grow past 1.1 GB, measured on a copy — 2026-12-13

Card d2e570a6f3d4, robot Graph. Code changed: `harness/graph/graph_worker.py` (commit 143f83f00).

**Short answer.** A restored worker holds 1.1 GB; three things take it past 2 GB, and one of them kept growing. (1) A
refresh that reads files parses them in the worker into model nodes, which hold far more than the plain nodes a restore
makes: the first refresh of the 363 files the catch-up had left took the worker from 1.7 to 2.25 GB in one order. (2)
Every check of a code file froze about 600,000 objects, 40 to 55 MB, much of it the nodes and rule objects it replaced,
and nothing freed them until a walk of everything the worker keeps, due only every 20 orders: after eight checks a walk
freed 2.15 million objects and 383 MB. With robots checking code all day, that is up to a gigabyte of garbage held
between walks. (3) Python's allocator keeps the memory it once used: after that walk, 519 MB sat free inside its arenas,
which Windows still counts as the process's. The fix: the worker now walks everything once its collections froze a
million objects since the last walk, so growth over edits stopped.

## How it was measured

- A `git clone --shared` of main at 47e49daa6 in the chat's scratchpad, with the main session's saved graph copied in
  (its folder paths rewritten to the clone's), and a CDD home and temp folder of its own.
- A driver script started the cdd server's toolsets in its own process, on the clone, and called them as a chat does:
  it opened the main session, warmed its kept worker as a chat's session warms it (`GraphReads.warm_worker`), caught up
  (`GraphReads.catch_up`, stopped after 240 s with 363 of 594 files left, then read by the first edit's refresh), then
  for 150 s renamed a story and back (`story.rename`), and checked a code file (`harness/graph/node_lines.py`, a line
  added) and a scenarios file (a comment added) as the chat bar does after each edit (`session.check_changed_artifact`).
- A probe loaded into the kept worker (`sitecustomize` on its path, nothing attached) answered between orders: private
  bytes, objects frozen, Python's allocator (`sys._debugmallocstats`), every object by type, and each string the objects
  hold, with the distinct ones. It also logged each order: its task, seconds, and private bytes before and after.
- Two runs of the same steps, before and after the fix. Each figure is one run; runs vary by about 5 %.

## Before and after

Private bytes of the main session's kept worker (MB). The memory a walk of everything frees is the garbage frozen.

| When | Before | After | Change |
|---|---|---|---|
| Worker warmed | 1,613 | 1,608 | <span style="color:gray">about the same</span> |
| Catch-up stopped at 240 s | 1,710 | 1,673 | <span style="color:gray">about the same</span> |
| First edit (its refresh read the 363 files left, 55 s) | 2,301 | 2,275 | <span style="color:gray">about the same</span> |
| After 12 edits | 2,338 | 2,276 | <span style="color:green">better</span> |
| After 20 edits | 2,385 | 2,281 | <span style="color:green">better</span> |
| Grown over the edits after the first | 84 | 6 | <span style="color:green">better</span> |
| Objects frozen after 20 edits | 7.47 million | 5.63 million | <span style="color:green">better</span> |
| Garbage a walk of everything then freed | 2.15 million objects, 383 MB of blocks | 314,000 objects | <span style="color:green">better</span> |
| Memory in use inside Python's allocator after 20 edits | 1,601 MB | 1,260 MB | <span style="color:green">better</span> |
| Free memory Python's allocator keeps inside its arenas | 206 MB | 456 MB | <span style="color:red">worse</span>: the walks free garbage the allocator keeps for reuse, not hand back |
| A check of the code file | 22.6-23.1 s | 22.7-23.1 s | <span style="color:gray">about the same</span> |
| A check of the scenarios file | 1.6 s | 1.6 s | <span style="color:gray">about the same</span> |

## What the worker holds, by object type (before the fix, after 20 edits)

| Kind | After warm and catch-up | After 20 edits | What it is |
|---|---|---|---|
| dict | 688,000, 232 MB | 929,000, 416 MB | node facts, and the parsed nodes' fields |
| list | 1.51 million, 134 MB | 2.32 million, 184 MB | |
| Edge | 898,000 | 1.18 million | the graph's 446,000 edges, and again each edge the worker's last answer keeps (*AnsweredGraph*) |
| Code bodies, call graphs, model children, typed members | 31,000 | 314,000 | Clean Engineering's parsed code (`CodeBody`, `CallGraph`, `ModelChildren`, `Typed`) |
| Story links, steps, examples | 0 | 125,000 | Stories' parsed scenarios files (`NodeLinks`, `MarkdownStep`, `Examples`) |
| Code lines kept for the copied-blocks measure | 162,000 | 162,000 | `CodeLine`, one a line of every code file |
| Strings | 3.31 million, 369 MB (873,000 distinct, 162 MB) | 3.91 million, 525 MB (942,000 distinct, 249 MB) | |
| Strings that are node ids | 727,000 for 106,000 ids, 105 MB | 398,000, 57 MB | the copies are the ends of the edges the last answer keeps, decoded from the saved file; a whole answer remakes them from the nodes' own ids |

**The node ids the lead asked about.** A worker restored from the saved file keeps each edge of its last answer
(*AnsweredGraph*, so a refresh answers only what changed) with the two ends' ids as decoded from the file: about 620,000
copies of 106,000 ids, about 48 MB, until its first whole answer, which makes those edges again from the nodes and their
own id strings. The graph's own edges hold their end nodes. Restoring practice by practice (card b9425cd866d9) can hand
the answer's edges the nodes' ids as it restores them.

## What stays, and what is left to do

| What stays | Size | Needed? |
|---|---|---|
| Garbage frozen between walks of everything | 40-55 MB a code check, up to 20 orders | No: fixed, walked once a million objects were frozen |
| Parsed nodes after a refresh reads files | about 520 MB once the catch-up's files are read | The worker parses what it reads; a node kept parsed holds its code bodies, call graphs and members. Turning a parsed node back into a plain node once the refresh answered would give most of it back: queued for the lead |
| Free memory Python's allocator keeps | 200-520 MB | Python keeps an arena while any block in it is used; only a worker started again gives it back. The idle stop (card c890c6a84557) does that after 2 minutes with no order (card c293e45a0c72) |
| The last answer's edges, ids decoded from the file | about 48 MB until the first whole answer | With card b9425cd866d9 |
| A check of one code file | 22-25 s in the worker | A defect of its own: `harness/graph/node_lines.py` with one line added; queued for the lead |

# Restoring the saved graph straight into nodes, measured before and after — 2026-12-13

Card b9425cd866d9, robot Graph. Code changed: commits 63508686a and 013199011.

**Short answer.** A server start and a worker start no longer hold the saved graph's records beside the graph. The file
is read from disk a piece at a time, each node is made once straight from its record, and each edge is recorded as the
link between the two nodes it names, so the peak is the graph itself plus the record being read. Opening main's graph
peaks at 761 MB instead of 1,298 MB, and the worker's restore at 943 MB instead of 1,231 MB. The file is unchanged: it
keeps every node's whole id, readable by a person.

## How it was measured

- A copy of main's saved graph (`.sessions/main/graph.json`, 247 MB: 105,799 nodes, 450,082 edges) in the chat's
  scratchpad, read in a Python process of its own with nothing else in it, so the live server's file was never held.
- **Server start:** the server's own open path, `GraphReads.open_saved`, on a graph of every practice. **Worker
  start:** a kept worker's start on a refresh order naming that file with its time and size, as `KeptGraph._built_anew`
  runs it: the graph held from the order (`GraphBuild.hold_sent`), then the answer it keeps (*AnsweredGraph*).
- Peak private bytes are Windows' peak commit of the process (`PeakPagefileUsage`); held is the private bytes after a
  collection. Each figure is two runs; runs varied by under 5 %.
- **Not measured:** a whole throwaway cdd server (`python -m harness.mcp`) on a clone. The two code paths above are the
  whole of what changed, measured alone; a server's own peak also counts everything else it holds, which this change
  does not touch.
- The restored graph was saved again before and after the change and compared: the same nodes, edges and violations,
  and each parent's edges of one kind in the same order. Only the order of one kind's edges across different parents
  changed: an edge reaching a node of a practice later in the file is recorded once every node is made, so those edges
  come last in their kind's list. The next save writes them there, and restores after it keep that order.

## Before and after

| Step | Before | After | Change |
|---|---|---|---|
| Server start: open the saved graph, time | 2.9 s | 2.8 s | <span style="color:gray">about the same</span> |
| Server start: peak private bytes | 1,298 MB | 761 MB | <span style="color:green">better</span>, 537 MB less |
| Server start: held once open | 960 MB | 755 MB | <span style="color:green">better</span>, 205 MB less |
| Worker start: hold the order's graph, time | 4.2 s | 3.1-3.2 s | <span style="color:green">better</span> |
| Worker start: hold the order's graph, peak | 1,193 MB | 765 MB | <span style="color:green">better</span>, 428 MB less |
| Worker start: with the answer it keeps, time | 6.7-6.9 s | 6.2-6.6 s | <span style="color:gray">about the same</span> |
| Worker start: with the answer it keeps, peak | 1,231 MB | 943 MB | <span style="color:green">better</span>, 288 MB less |
| Worker start: held once ready | 1,216 MB | 939 MB | <span style="color:green">better</span>, 277 MB less |
| Copies of node ids in the worker's last answer's edges | one decoded copy of each end, about 48 MB | none: the nodes' own ids | <span style="color:green">better</span> |

**Why less is held after, not only at the peak.** Decoding the whole file left Python's allocator holding the memory
the records used, about 200 MB, which it keeps for reuse rather than handing back. A record at a time leaves no such
heap behind. The worker also no longer keeps the order's decoded file while it works out the answer it keeps.

**What is left.** The worker's answer (*AnsweredGraph*) is still a second, saved copy of every node's record and every
edge, about 180 MB, kept so a refresh answers only what changed; its ids are now the nodes' own. The server's reading of
a worker's whole answer goes the same way as the open (`GraphPractices.hold_file`).

# What a kept worker holds once a refresh has answered, before and after letting it go — 2026-12-13

Card d8e1a081e014, robot Graph. Code changed: commits e7ca9e8fd and 21f87ce4a.

**Short answer.** The parsed nodes were not what held the memory. After a refresh of 360 files, the nodes the refresh
read hold about 54 MB of objects only parsing made: code bodies, source facts, and the examples' scopes. The memory was
held by the 26,000 nodes the refresh had replaced, together with the 380,000 edges and 1 million tuples they reach,
which stayed alive until the next refresh. Two references kept them alive. The first was the refresh's rule reach
(*RuleReach*, kept by the graph build until the next build), which holds every practice's nodes from before the
refresh. The second was the place each node held, kept by each practice for the next refresh (*PlacesHeld*), which keeps
the nodes the refresh let go of. A refresh now lets go of both once its build is done. Memory in use inside Python's
allocator after a refresh fell from about 1,370 MB to about 1,080 MB, about 290 MB less. The edges of one kind now share one
type, where a refresh of 360 files made 260,000 of them.

## How it was measured

- A copy of main's saved graph (`.sessions/main/graph.json`, 247 MB: 105,175 nodes, about 447,000 edges) in the chat's
  scratchpad, restored and refreshed in a Python process of its own, with a CDD home and a temp folder of its own, as a
  kept worker does it (`KeptGraph.carry_out`): the first order restores the saved file, then three refresh orders, each
  starting from the worker's last answer, each reading the same 360 files of this checkout again (240 code files of
  `harness` and `cdd_guidance`, and 120 scenarios files of `story_tests`) without running the rules, as the catch-up's
  reads do.
- After each order the script collects the garbage, then reads the process's private bytes (memory the process holds, in
  RAM or the page file), its peak, the bytes in use and free inside Python's allocator (`sys._debugmallocstats`), and the
  nodes alive that no practice holds any more.
- The before figures are the same script with the change switched off in that process alone (`GraphBuild._reach_let_go`
  doing nothing). Two runs each. Other robots used the machine at the same time, so the times varied by up to 30 s and
  the private bytes by up to 70 MB from run to run.
- What holds what was found by walking every object reached from the worker's graph and from the modules, each object
  counted once, and by following the references back from a node no practice holds.

## Before and after

| After the order | Before | After | Change |
|---|---|---|---|
| Worker started, graph restored: private bytes | 999 MB | 997 MB | <span style="color:gray">about the same</span> |
| First refresh of the 360 files: memory in use inside Python's allocator | 1,355-1,390 MB | 1,058-1,082 MB | <span style="color:green">better</span>, about 290 MB less |
| Second refresh of them | 1,335-1,388 MB | 1,094-1,096 MB | <span style="color:green">better</span> |
| Third refresh of them | 1,341-1,393 MB | 1,096-1,134 MB | <span style="color:green">better</span> |
| First refresh: private bytes | 1,793-1,842 MB | 1,737-1,812 MB | <span style="color:gray">about the same</span>: Python keeps the freed blocks for reuse |
| Third refresh: private bytes | 1,872-1,898 MB | 1,818-1,835 MB | <span style="color:green">better</span>, about 60 MB less |
| Third refresh: peak private bytes | 1,964-1,982 MB | 1,899-1,926 MB | <span style="color:green">better</span>, about 60 MB less |
| Nodes alive that no practice holds, after the first refresh | 26,174 | 8,155 | <span style="color:green">better</span> |
| Edge objects alive after the first refresh | 1.28-1.30 million | 0.89 million: the graph's and its last answer's | <span style="color:green">better</span> |
| Edge types a refresh made | 260,000 | none: one for each kind, place and display | <span style="color:green">better</span> |
| Time of a refresh of the 360 files | 59-89 s | 58-85 s | <span style="color:gray">about the same</span>: it varied with the machine's load |

**Why private bytes fall less than the memory in use.** Python's allocator gives memory back to Windows only when a
whole 1 MB arena of it is empty. The nodes a refresh let go of are spread across arenas that also hold nodes still in
use, so their memory stays inside the process as free blocks, about 210-290 MB after. The next refresh reuses those
blocks instead of asking Windows for more. That is why private bytes after three refreshes, and the peak, are lower
even where the first refresh shows little difference.

## What held the memory, after the first refresh, before the change

| Held by | Size | Freed now? |
|---|---|---|
| The refresh's rule reach (*RuleReach*, `GraphBuild._reach`): every practice's nodes from before the refresh, and through the 26,000 replaced among them their old edges and facts | about 220 MB in use | Yes: let go of once the build is done |
| The places kept for the next refresh (*PlacesHeld*, reader `places before a refresh` of *NodesTouched*): the 18,000 restored nodes the refresh let go of | about 46 MB in use | Yes: settled once the build is done |
| A type made for each edge recorded (`EdgeType.from_kind`) | 260,000 objects | Yes: one per kind, place and display |
| What the parsed nodes hold that only parsing needs: code bodies, source facts, the examples' scopes | about 54 MB for the 26,000 nodes read | Kept: the rules a later batch runs on those nodes read them, and stripping them would save at most about 20 MB a refresh this size |
| Clean Engineering's code index (`reading.code_index`) | about 160 MB | Kept on purpose: a later check reads it |
| Clean Engineering's kept operations, and the copied-blocks and near-copies caches | about 37 MB, 66 MB and 30 MB | Kept on purpose, for the same reason |
| The worker's last answer (*AnsweredGraph*) | about 260 MB | Card bf5aab794c17 |

## What is left

| What stays | Size | Next step |
|---|---|---|
| The nodes a refresh replaced, kept by a reader of Clean Engineering's kept operations that is asked again only when its rules run (`BodyCopies`, `KeptOperations.taken` in `cdd_guidance/practices/clean_engineering/reading/kept_bodies.py`): it keeps them in its own `held` and in its touched nodes until it is next asked | 11,000-13,000 parsed nodes after the second and third refresh, one refresh's worth | Queued for the lead: it is in Clean Engineering's reading, another robot's code |
| Free blocks Python's allocator keeps inside its arenas | 210-290 MB after a big refresh | Reused by the next refresh; the idle stop (card c890c6a84557) gives them back to Windows |

# The kept worker's last answer without a second copy of the graph — 2026-12-13

Card bf5aab794c17, robot Graph. Code changed: commit 80aa367fb.

**Short answer.** The kept worker's last answer (*AnsweredGraph*) kept a copy of every node's record and every edge,
186 MB in use for main's graph, so a refresh could tell what it changed. The graph the worker holds is that answer, so
the answer now keeps only a fingerprint of each node's record, of each edge's type and facts beside the ids of the nodes
it reaches, and of each node's violations, 50 MB; a refresh compares what it touched, as it is now, with those
fingerprints, and still answers only what changed. The worker holds 136 MB less after a refresh, and 151 MB less
private memory once it has restored the graph. Main's saved graph is 247 MB on disk; a worker that has just restored it
now uses 705 MB inside Python's allocator (2.9 times the file) and 847 MB of private memory (3.4 times).

## How it was measured

- The method of card d8e1a081e014, so the numbers compare: a copy of main's saved graph (`.sessions/main/graph.json`,
  247 MB: 106,133 nodes, 451,348 edges, 15,818 violations) in the chat's scratchpad, restored and refreshed in a Python
  process of its own, with a CDD home and a temp folder of its own, as a kept worker does it (`KeptGraph.carry_out`):
  the first order restores the saved file, then three refresh orders, each starting from the worker's last answer,
  each reading the same 360 files of this checkout again (240 code files of `harness` and `cdd_guidance`, 120 scenarios
  files of `story_tests`) without running the rules.
- After each order: garbage collected, then private bytes, their peak, and the memory in use and free inside Python's
  allocator (`sys._debugmallocstats`). At the end, the memory in use before and after letting go of the worker's last
  answer: what the answer holds alone.
- Before is the code just before 80aa367fb, after is 80aa367fb; two runs each. Other robots used the machine at the same time.

## Before and after

| After the order | Before | After | Change |
|---|---|---|---|
| What the worker's last answer holds alone, in use | 186 MB | 50 MB | <span style="color:green">better</span>, 136 MB less |
| Worker started, graph restored: time | 10.9-11.6 s | 12.2-13.1 s | <span style="color:red">worse</span>, about 1.3 s: each node's record is written as JSON once to take its fingerprint |
| Worker started: memory in use inside Python's allocator | 820 MB | 705 MB | <span style="color:green">better</span>, 115 MB less |
| Worker started: private bytes | 998-1,000 MB | 847 MB | <span style="color:green">better</span>, 151 MB less |
| Worker started: peak private bytes | 1,151 MB | 1,169-1,170 MB | <span style="color:gray">about the same</span> |
| First refresh of the 360 files: memory in use | 1,083-1,084 MB | 951 MB | <span style="color:green">better</span>, 133 MB less |
| First refresh: private bytes | 1,722-1,723 MB | 1,592 MB | <span style="color:green">better</span>, 130 MB less |
| Third refresh: memory in use | 1,122-1,123 MB | 987 MB | <span style="color:green">better</span>, 135 MB less |
| Third refresh: private bytes | 1,748-1,752 MB | 1,618-1,620 MB | <span style="color:green">better</span>, 130 MB less |
| Third refresh: peak private bytes | 1,825-1,830 MB | 1,691-1,694 MB | <span style="color:green">better</span>, 135 MB less |
| Time of a refresh of the 360 files | 61-75 s | 60-74 s | <span style="color:gray">about the same</span> |
| What the third refresh answered, the files unchanged since the second | 542-7,486 bytes | 542 bytes | <span style="color:gray">about the same</span>: only what changed; the second and third runs before read files other robots were writing |

**The worker's memory against the file.** Main's graph is 247 MB on disk. A worker that has restored it now holds 705 MB
in use (2.9 times the file); after a refresh of 360 files, 951-987 MB in use (3.9-4.0 times) and 1.6 GB of private
memory, of which about 220 MB is free blocks Python's allocator keeps for the next refresh. The rest is the graph
itself, the parsed nodes a refresh keeps, and Clean Engineering's code index and caches, measured on card d8e1a081e014.

## What is left in the answer

| What stays | Size, estimated from the counts | Why |
|---|---|---|
| The id each node was answered under, by the node object's identity (`_id_of`) | about 15 MB | A node renamed in place is found gone from under its old id |
| A fingerprint of each node's record, by its id | about 10 MB | Tells whether a node the refresh touched changed |
| By each node edges leave and each kind, the ids of the nodes they reach, in order, and each edge's fingerprint | about 25 MB | Tells which edges went, came, changed or moved; an edge with no facts shares one fingerprint with every edge of its type |

Queued next for the graph's memory: card 8ec20655334b (Clean Engineering's kept operations keep the nodes a refresh
replaced) and card aef258b862b9 (memory near the file size, by object kind).

# The graph held in memory against the saved file, by object kind — 2026-12-13

Card aef258b862b9 (card b9425cd866d9 carried on), robot Graph.

**The goal.** Main's saved graph is 247 MB on disk (106,200 nodes, 450,715 edges). Held in memory, the same graph
should come close to that.

## How it was measured

- A copy of main's saved graph (`.sessions/main/graph.json`, 247 MB) in the chat's scratchpad, opened in a Python
  process of its own with a CDD home and a temp folder of its own, the way the cdd server opens a session's graph
  (`GraphReads.open_saved`), then a collection. Private bytes from Windows (`PrivateUsage`), and the memory in use
  inside Python's allocator (`sys._debugmallocstats`, blocks of 512 bytes and less, which is nearly all of the graph).
- **By kind:** every object reached from each part of the graph, each counted once, in this order: the edges and their
  facts, each node's fields, each practice's edge index, then the rest of each practice's reading. The sizes are
  `sys.getsizeof`, which does not count the fields Python 3.12 keeps beside an object of a class with no fixed fields
  (its values array, 60-130 bytes an object): that is most of the gap between the sum (466 MB) and the memory in use.
- Two runs of each figure; they differed by under 1 %.

## What the graph holds, by kind, before any cut

Opened: 793 MB of private bytes, 666 MB in use inside Python's allocator, 2.7 times the file.

| Part | MB | What it is |
|---|---|---|
| Each node's facts (`node.data`) | 149 | 922,000 strings (64 MB, 38.6 MB of them second copies of a word already held, mostly the facts' names, since each record is decoded on its own), 55 MB of dictionaries, 29 MB of lists |
| Each practice's index of the node pairs each kind of edge joins (`EdgeIndex._pairs`) | 75 | a tuple of two `id` numbers for every edge (25 MB of tuples, 29 MB of numbers), in sets (21 MB) |
| The facts of each edge | 57 | an empty dictionary of its own for each of the 450,000 edges that keep none (29 MB), and the facts of the rest |
| Each node's rules, made at the restore for each node holding a violation (`node._rules`) | 37 | 262,000 rule objects (`GraphRule`) for 12,000 nodes, beside their fields' values arrays |
| Each node's source (`Source`) | 18 | the file name a second time for each node (10.4 MB of second copies of 2,869 file names) |
| The edges themselves | 22 | 48 bytes an edge, beside its values array |
| The edges reaching each node, and leaving each parent by kind (`_to_child`, `_from_parent`) | 34 | a list for each node, keyed by its `id` |
| Node ids | 17 | one string each, needed |
| Each node's place in the explorer tree (`NodeTree`) | 12 | an object and an empty dictionary for each node |
| Each practice's nodes held by file (`PracticeNodes._held`) | 8 | |
| Node names, types, children lists, the node objects | 23 | each node's type name held as a string of its own (5.3 MB for 42 types) |
| **Sum of the objects' own sizes** | **466** | |
| Fields kept beside objects with no fixed fields, and the allocator's rounding | about 200 | the difference to the 666 MB in use |

## The cuts, one commit each

| Cut | Private bytes | In use | Change |
|---|---|---|---|
| Before | 793 MB | 666 MB | |
| An edge keeps fixed fields (`__slots__`), and an edge keeping no fact shares one empty mapping | 756 MB | 629 MB | <span style="color:green">better</span>, 37 MB less |
| The edge index keeps no set of each edge's two ends; an edge held twice is found along the shorter of its parent's edges of its kind and the edges reaching its child, which the index keeps anyway | 685 MB | 579 MB | <span style="color:green">better</span>, 50 MB less in use, 72 MB less private; opening took the same 3.2 s |
| One copy of each short word the records name (facts' names and short values, types, names, files, stages, violations' files and rules), kept while the file is read (*SharedWords*); each node's facts made again with the kept names | 497 MB | 395 MB | <span style="color:green">better</span>, 184 MB less in use: the strings counted 70 MB of second copies, and the facts' mappings made again hold less than those the decoder made; opening took 3.5 s, 0.3 s more. The graph saved again holds the same nodes, edges and violations as the file |
| A rule on a node (`GraphRule`), a node's place in the explorer tree (`NodeTree`) and its source (`Source`) keep fixed fields; a place holds no mapping of groups until its node has one | 471 MB | 369 MB | <span style="color:green">better</span>, 26 MB less in use (13 MB of it the 262,000 rules) |
| A node's rules are made the first time each is asked for: a restore makes on a node holding a violation the rule of each violation, not the twenty others its type carries | 437 MB | 339 MB | <span style="color:green">better</span>, 30 MB less in use; the graph saved again holds the same violations |

## Before and after, server and worker

Two runs each, the code before the card (4dcba40ad, in a scratch worktree) and after (e5f572d4b), on the same copy.

| Step | Before | After | Change |
|---|---|---|---|
| Server start: open the saved graph, time | 2.8-3.0 s | 3.4-3.5 s | <span style="color:red">worse</span>, about 0.5 s: each node's facts are made again with the kept words |
| Server start: private bytes once open | 795 MB | 437-438 MB | <span style="color:green">better</span>, 357 MB less |
| Server start: peak private bytes | 801 MB | 451-452 MB | <span style="color:green">better</span> |
| Server start: in use inside Python's allocator | 666 MB | 339 MB | <span style="color:green">better</span>, 1.4 times the file (2.7 before) |
| Worker start: hold the order's graph, time | 3.4-3.5 s | 3.6-3.9 s | <span style="color:gray">about the same</span> |
| Worker start: with the answer it keeps, time | 5.7-6.0 s | 5.7-6.1 s | <span style="color:gray">about the same</span> |
| Worker start: private bytes once ready | 848-849 MB | 491-492 MB | <span style="color:green">better</span>, 357 MB less |
| Worker start: in use once ready | 716 MB | 389 MB | <span style="color:green">better</span>, 1.6 times the file (2.9 before) |

The private bytes include about 50 MB the Python process and its imported modules hold before any graph is read.

## What is left, by kind, after the cuts

The objects' own sizes, as before (305 MB summed; 339 MB in use).

| Part | MB | Could it go? |
|---|---|---|
| Each node's facts: mappings 55 MB, lists 29 MB, strings 26 MB (now each one copy) | 110 | The facts are what the file holds; a mapping per node is about twice the text it was read from. Holding them as fixed fields per node type would mean every reader of `node.data` reading them another way |
| The edges themselves, 72 bytes each with fixed fields | 33 | Needed |
| The facts of the edges that keep some | 28 | Mostly the lines a call is named on, as words |
| The edges reaching each node and leaving each parent by kind (`_to_child`, `_from_parent`), keyed by each node's `id` | 41 | The `id` numbers are 7.6 MB; keying by the node itself would drop them, with care that an emptied entry lets its node go |
| Node ids | 17 | Needed: the file keeps whole ids |
| The rules of the 12,000 nodes holding a violation, and the violations | 23 | Only the violated rules now |
| Each node's source, place in the tree, children list and the node itself | 29 | A node keeps a dictionary of fields beside it (about 14 MB, not counted here): fixed fields on `Node` would save it, but `Node`'s subclasses and the earlier-reads recorder read a node's `__dict__` |
| Each practice's set of the nodes held (`PracticeNodes._held`) and its other indexes | 17 | |

# Clean Engineering's kept operations let go of the nodes a refresh replaced — 2026-12-14

Card 8ec20655334b, robot Graph. Code changed: commit 6184110d6.

**Short answer.** Three parts of Clean Engineering's compared facts compare each operation with the others and keep what
they read from one record to the next (*KeptOperations*): the exact and near copies (`BodyCopies`), the bodies of one
shape (`SameBodies`) and the values handed down (`HandedDownParameters`). A refresh that reads an operation again with
nothing the part reads changed carries the part instead of running it, and the part kept the operation it had read, in
its own operations held and its groups, and kept every node touched since it last ran, until it next ran. Each refresh
of the 360 files left 4,285 more replaced nodes alive, 8,570 after the third. Now a carried part puts each operation
read again in the place of the one it replaces (`KeptOperations.carried`), and once the refresh is done each keeps only
the touched nodes its next record reads (`PracticeReading.refresh_ends`, called where the build lets go of its reach).
The nodes no practice holds stay at 3,549 after every refresh, and memory in use stays flat: 23 MB less in use after the
third refresh.

## How it was measured

- The method of card d8e1a081e014, so the numbers compare: a copy of main's saved graph (`.sessions/main/graph.json`,
  248 MB) in the chat's scratchpad, restored and refreshed in a Python process of its own, with a CDD home and a temp
  folder of its own, as a kept worker does it (`KeptGraph.carry_out`): the first order restores the saved file, then
  three refresh orders, each starting from the worker's last answer, each reading the same 360 files of this checkout
  again (the first 240 code files of `harness` and `cdd_guidance` by name, and the first 120 scenarios files of
  `story_tests`) without running the rules.
- After each order: garbage collected, then private bytes and their peak, the memory in use inside Python's allocator
  (`sys._debugmallocstats`), the nodes alive that no practice holds, and, for each part, the operations it holds, the
  nodes it keeps as touched (its own, and those *NodesTouched* keeps for it), and how many of those no practice holds.
- Before is e4d4b18a8 in a scratch worktree, after is 6184110d6; two runs each, on the same copy.

## Before and after

| After the order | Before | After | Change |
|---|---|---|---|
| Worker started, graph restored: in use | 387 MB | 387 MB | <span style="color:gray">about the same</span> |
| First refresh: in use | 635 MB | 635 MB | <span style="color:gray">about the same</span>: the parts ran over every operation, as the first record after a restore does |
| Second refresh: in use | 650 MB | 638 MB | <span style="color:green">better</span>, 12 MB less |
| Third refresh: in use | 663 MB | 640 MB | <span style="color:green">better</span>, 23 MB less |
| Third refresh: private bytes | 1,145-1,171 MB | 1,130 MB | <span style="color:green">better</span>, 15-41 MB less |
| Third refresh: peak private bytes | 1,208-1,215 MB | 1,197-1,199 MB | <span style="color:green">better</span>, about 15 MB less |
| Nodes alive that no practice holds, after the second refresh | 7,935 | 3,549 | <span style="color:green">better</span> |
| Nodes alive that no practice holds, after the third refresh | 12,321 | 3,549 | <span style="color:green">better</span>: before, each refresh added 4,285 |
| Replaced nodes kept by each of the three parts, after the third refresh | 8,570 | 0 | <span style="color:green">better</span> |
| Nodes kept as touched for the values handed down, after the third refresh | 29,555 | 13,177 | <span style="color:green">better</span>: at 30,000 the part forgets which were touched and its next record compares every operation again |
| Time of a refresh of the 360 files | 46-54 s | 43-58 s | <span style="color:gray">about the same</span> |

## What is left

| What stays | Size | Why |
|---|---|---|
| The 3,549 nodes alive that no practice holds, the same after every refresh | 3,549 objects | Parts of the models the reads parse that the graph never holds as nodes (stories, properties, parameters, invariants and operations of the parsed models), held by the model objects that read them; they do not grow from one refresh to the next |
| Nodes a part keeps as touched that the practice still holds | 4,370 for the copies and shapes, 13,177 for the values handed down | Only their entries: the nodes are the graph's own. The next record reads them again |

# A graph let go of, or replaced whole, freed with no whole walk of the heap — 2026-12-14

Card 31d5f328a751, robot Graph. Code changed: commit 2f170995a.

**Short answer.** A graph is frozen out of the collector's reach (*SettledHeap*), and since card 594188cee54d a whole
walk of the heap waits for a quiet stretch three times as long as the last walk, so a session graph let go of, or a graph
replaced whole by a worker's answer, stayed in the cdd server until that stretch came: with the collector off, every one
of main's 106,307 nodes stayed alive after its graph was let go of. Each node was held in cycles, a node and its place in
the explorer tree (*NodeTree*), a parent and its children, the relationship groups the tree makes, and a rule and the
violations it found. Now a graph let go of, or holding a saved graph's nodes in place of its own, cuts each node's ties
to the others as it forgets them (`Node.cut_ties`, `PracticeLoading.let_go`), so reference counting frees every node at
once: 255 MB less in use after a let-go with no walk, 256 MB less after a whole replacement. A tree placed whole again
also lets go of the groups it made before (`NodeTree.leave`), which it orphaned, about 72,800 on main's graph, as garbage
for the collector: 20 MB less in use while a graph is held. A load from nothing still only closes its practices, since a
practice may hold again the very objects it parsed before.

## How it was measured

- A copy of main's saved graph (`.sessions/main/graph.json`, 249 MB, 106,307 nodes) in the chat's scratchpad, opened
  in a Python process of its own, with a CDD home and a temp folder of its own, as the cdd server opens a session's
  graph (`GraphReads.open_saved`), its explorer trees placed as the warm read places them (`place_each_tree`), and what
  was new settled as the server settles it (`SettledHeap.settle_new`).
- Then let go of as the idle sweep lets it go (`GraphReads.let_go`, the graph dropped), with no collection and no walk;
  or, in a second set of runs, the same saved file held in its place as the server holds a worker's whole answer
  (`GraphPractices.hold_file`). Last, for reference, the heap unfrozen and walked whole.
- Private bytes from Windows, the memory in use inside Python's allocator (`sys._debugmallocstats`), and the nodes
  alive, counted through a weak reference to each.
- Before is 291ed18ed in a scratch worktree, after is 2f170995a; two runs each, on the same copy. The runs agreed within
  3 MB.

## Before and after

| Step | Before | After | Change |
|---|---|---|---|
| Graph held, trees placed: in use | 416 MB | 396 MB | <span style="color:green">better</span>, 20 MB less: the groups a placing orphaned are freed |
| Graph held, trees placed: private bytes | 500-502 MB | 483-484 MB | <span style="color:green">better</span> |
| Let go of, no walk: nodes alive | 106,307 | 0 | <span style="color:green">better</span> |
| Let go of, no walk: in use | 295 MB | 40 MB | <span style="color:green">better</span>, 255 MB less; 37 MB is the process with no graph |
| Let go of, no walk: private bytes | 434-435 MB | 216-219 MB | <span style="color:green">better</span>, 216 MB less; Python's allocator keeps arenas it still uses a part of |
| Time to let go of the graph | 0.06-0.08 s | 0.41 s | <span style="color:red">worse</span>, 0.35 s more: each node's ties are cut on the idle sweep's thread |
| The whole walk after it | 0.7 s | 0.0 s | <span style="color:green">better</span>: nothing of the graph is left for it |
| Replaced whole by the saved graph, no walk: nodes of the old graph alive | 106,307 | 0 | <span style="color:green">better</span> |
| Replaced whole, no walk: in use | 592 MB | 336 MB | <span style="color:green">better</span>, 256 MB less |
| Replaced whole, no walk: private bytes | 718-720 MB | 431-432 MB | <span style="color:green">better</span>, 288 MB less |
| Time to hold the saved graph in place | 3.8-4.0 s | 4.2 s | <span style="color:gray">about the same</span>, about 0.3 s more for cutting the old nodes' ties |

## What is left

| What stays | Why |
|---|---|
| The let-go graph's own objects (*Graph*, each practice's part, readings) | They hold each other, so the collector frees them, but they hold no node any more: a few MB at most |
| The whole settle a session asks for once it lets go of a graph (`SessionGraph._settled_once_let_go`) | It now finds next to nothing to free, yet still leaves a whole walk to do; whether to drop it is for the session's code (`space/session`), not this card |
| The 3,549 parsed-model parts of card 8ec20655334b | A refresh's partial drop keeps its plain close, untouched here; they did not fall out of this change |
