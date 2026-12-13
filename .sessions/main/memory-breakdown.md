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
