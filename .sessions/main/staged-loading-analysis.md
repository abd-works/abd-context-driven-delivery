# Would loading the graph in stages make CDD much faster and smaller? — 2026-12-13

Card bc66e38cdd21, robot Analysis. No code was changed for this analysis.

The question: when a view opens, load only the top of the graph (the story map, the module structure, the bounded
contexts and aggregates), and load a node's children, facts and edge ends only when a person opens it; or keep loading
everything but in the order the person opens things. The person sharpened it: assume the saved graph is missing or out
of date and every practice is on; open a session by reading each practice's containment and names only; open a story by
reading its scenarios and steps and the ends of their edges, about 3-5 classes, 1-2 screens and 1 aggregate, plus a
little spill; maybe read a whole fidelity at once where that is easier.

**Short answer.** Staged loading of the graph itself would not make CDD much faster, and it would cost a redesign of
the graph's reading, refreshing, rules and saving. Loading the saved graph whole takes 3.4 s, off every call's path,
and reading only the names from the source files takes as long. What is slow now is a few places that walk every node
of the graph on every call: the Files app's graph view (16.5-19.5 s every call, for one file) and the Graph app's
explorer tree (6.5-8.7 s every call for Clean Engineering, 18 s for every practice). Those two views also make rule
objects for every node they pass and keep them, up to 0.93 GB per graph. Memory goes mostly to three copies of one
graph: the main session and two sessions whose worktrees are gone each keep the same folder's graph in the server and
in a kept worker of its own. Making the views answer only what they show, as the person's idea asks, and keeping one
graph per folder, give most of the gain at a small fraction of the cost.

## How it was measured

- On copies only: the main session's saved graph copied at 14:48 into the scratchpad (239 MB), a copy of this
  repository at HEAD a19c29b4a made with `git archive` (68 MB, no `.sessions`, no design canvas versions), and a CDD
  home of its own. Nothing ran on the live server, and no server ran on a worktree.
- Each timing is one run in one Python process with nothing else in it, on a machine shared with other robots, so they
  vary by about 10 %. Memory is the process's private bytes and working set, read from Windows after each step.
- Figures marked *reused* come from other robots' work, not measured again: `performance-audit-20261211.md`,
  `performance-plan-20261211.md` (this folder), the Memory robot's card e7b35642083b, and the figures the lead passed on.

## What the graph holds

| Practice | Nodes | Edges | Rule findings | Share of the saved file |
|---|---|---|---|---|
| Clean Engineering | 60,639 (26,168 parameters, 20,394 operations, 4,806 classes) | 264,039 (166,066 of them calls: `invokes` and `invokedBy`) | 7,990 | 155 MB, 65 % |
| BDD | 25,963 (15,857 observations) | 121,771 (95,437 of them a spec's calls into Clean Engineering) | 1,741 | 52 MB, 22 % |
| Stories | 16,009 (10,952 steps, 2,533 scenarios, 1,236 stories) | 37,712 | 5,397 | 40 MB, 17 % |
| UX | 458 (428 interactions, 1 screen) | 2,031 | 24 | 2 MB |
| DDD | 560 | 1,609 | 189 | 1 MB |
| **Whole graph** | **103,629** | **427,162** | **15,341** | **239 MB** |

Two of every five edges are calls between code and the specs that test it. They are what the code rules read to decide
whether an operation is used, proven by a test, or copied, and they are exactly the edges a story never opens.

## Where time goes now

| What | Time | What it spends it on | Source |
|---|---|---|---|
| Server start: the saved graph restored | 3.4 s, in the background | reading and decoding 239 MB, then holding 103,629 nodes and 427,162 edges | measured |
| — by practice, each restored alone | Clean Engineering 2.1 s, BDD 0.66 s, Stories 0.48 s, DDD and UX 0.04 s each | | measured |
| Server start: every explorer tree placed | 4.2-6.5 s, in the background beside the worker's warm | | measured; reused |
| Server start: the kept worker warmed | 21-24 s, in the background | each practice's newest file read again in the worker, so the first check finds its caches warm | reused |
| Graph built whole from the files (no usable saved graph) | 152-194 s | every practice read, linked and checked | reused (robot 19) |
| Names only: every source file read and parsed for its class and member names, every markdown heading | 3.4 s (2,198 Python files 2.6 s, 902 TypeScript files 0.16 s, 831 markdown files 0.15 s, the folder walk 0.6 s) | the floor of the person's step (1) for Clean Engineering and Stories | measured |
| A refresh of one small file, warm | 0.4-0.5 s | | reused |
| A check of one file after the first | 0.5-0.55 s; the first after a start 2.7-3.1 s | | reused |
| A node edit | story rename 0.17 s, class rename 0.27 s, the edit's fidelity lookup 0.01 s | only the nodes of the file it writes | reused (lead) |
| Validate of one scenarios file after a step was reworded | 1.6-1.9 s; a model document 1.3-1.5 s | | reused |
| A batch of the background rule run | about 0.2 s whatever it runs | | reused (card 0a45fcb26c4c) |
| Graph app: `graph.explorer_trees`, every practice, first call | **18 s** | serialising every practice's whole tree, then filtering it, then sending one level | measured |
| Graph app: `graph.explorer_trees`, Clean Engineering | **6.5-8.7 s every call** | the same, for 60,639 nodes | measured |
| Graph app: `graph.explorer_trees`, Stories | 0.3 s | | measured |
| Files app: `session.graph_trees` for one file (`harness/graph/graph.py`, `.context/story-map.md` or `ux.json`) | **16.5-19.5 s every call** | `Filter._named_from_folder` works out each node's path from the folder with `os.path.relpath`, for about 190,000 nodes, though the request names one file; then the whole tree is serialised | measured, and profiled at 23 s |
| Opening a branch (`explorer_branch` of an epic), `return_nodes` of one class or every story | 0.00 s; 0.3 s | | measured |
| Board (`board.overview`) | 0.1-1 s | reads the validation reports, not the graph | reused |
| Design canvas (`ux.render_story_canvas`) | not measured (Mockup's area) | the whole story map with each story's screens, classes and examples; `graph.js` is 75 MB | reused |

## Where memory goes now

| What | Memory | Source |
|---|---|---|
| The server | 2.3 GB working set; private bytes 3.2 GB at 14:31, rising to 4.5 GB by 14:43 | reused (Memory robot) |
| Three kept graph workers | 1.4-1.85 GB each | reused (Memory robot) |
| **All of it** | **about 6.6 GB** | lead |
| Why three workers | the main session and two sessions whose worktrees are gone (`comment-on-violations-and-tickets-from-the-board`, `story-explorer-class-boxes-docked-below-with-examples`) all fall back to the main checkout, so the server keeps three graphs of the same folder and each warms a worker of its own | reused (Memory robot) |
| One graph restored from its saved file | 0.98-1.08 GB private, 2.7-3.4 million objects (Memory robot: 878-960 MB, the nodes' facts 209 MB, the edge index 100 MB, the empty sets and list of each of 242,511 rule objects 118 MB) | measured; reused |
| — by practice | Clean Engineering 647 MB, Stories 185 MB, BDD 161 MB, DDD and UX about 10 MB each | measured |
| One graph read whole in a process, as a worker holds it | 1.68 GB (403 MB of strings, 176 MB of them second copies of a file's text) | reused (Memory robot) |
| Added to a graph by one explorer view, and kept | Clean Engineering's tree: +190 MB, 1.03 million objects, nearly all of them rule objects (`GraphRule`, 883,478 alive after it) made for every node the view passed; every practice's tree: +930 MB | measured |

The last line is part of why the server grows past 1 GB a graph: each graph a view has looked at holds a rule object
for every node and rule, whether the node broke the rule or not.

## What each view, edit and rule needs of the graph

| Who reads | What it needs | Could it run on part of the graph? |
|---|---|---|
| Graph app explorer tree | one level of each practice's tree, with a mark on each entry that breaks a rule, and the count of entries below | **Yes.** It sends one level today but builds the whole tree to do it |
| Files app graph view | the nodes read from the listed files and the way from each practice's root down to them | **Yes.** The graph already keeps nodes by file (`NodesByFile`); today it asks every node instead |
| Opening a branch, `return_nodes` | one node and its children, or the nodes a filter matches | Yes; already fast |
| Story editor and story map views | the story map with its stories' scenarios and steps | Stories alone; but Stories reads the map together with every scenarios file (10,418 nodes) |
| Design canvas | the story map in the canvas's scope, the screens each story is shown on, the classes and examples its steps name | Stories and UX whole, the classes the steps reach |
| Board | the validation reports | Needs no graph |
| A node edit | the nodes of the file it writes (0.01-0.27 s already) | Yes, and already does |
| A refresh and a check | the changed file's nodes, the practices that file can change (`GraphBuild._read_again`), and every rule whose findings the change can reach (`RuleReach`) | Partly: the reach is worked out from the whole practice's facts |
| Validate | the fidelity's rules over the files named, and the rules over every file for the findings inside them | Only with the whole practice for the rules below |

### Rules that need the whole practice or another practice

| Practice | Rules over the whole practice | Rules whose findings depend on every file | Share of the practice's findings from them |
|---|---|---|---|
| Clean Engineering | 18 of 75: one-way dependencies, depend toward stability, deep module, layer separation, shape classes around resources, eliminate duplication, delete unused classes and operations, check use the graph cannot see, make module-only operations private, connect disconnected classes, merge one-class packages, put logic on the owning resource, hold state on the object, seam names current code, increase reuse per story, do not invent parallel object models, conforms to schema | 15, plus operation-has-a-proving-test and declared-exception-raised-by-a-test, which read BDD's calls | 5,381 of 7,990, 67 % |
| DDD | the same 18 code rules, which it shares with Clean Engineering | 13 | 2 of 189 here |
| Stories | conforms to schema | none, but its link rules read other practices: steps trace to domain operations (831 findings) and code steps invoke code (513) read Clean Engineering and DDD; domain terms link to the model (82) reads the model documents | 19 % from the whole-practice rule; most of the rest need the links |
| UX | conforms to schema | none; every scenario in scope reaches a screen and shown links name a node read Stories | |
| BDD | conforms to schema, no implementation | none; unit tier fakes every boundary reads Stories | 12 % |

The order the practices read in says the same about links: Stories reads after Clean Engineering and DDD, UX after
Stories, Clean Engineering and DDD, and BDD and DDD after Clean Engineering (`reads_after`). Since CDR 0004, whatever
compares a node with the rest of its practice (a module's public classes, an import cycle, a copied body, whether
anything uses a class) is a fact the practice records over every node when its read ends, so those facts are only
right once the whole practice is read.

## The person's shape, measured

### (1) Opening a session by names and containment only

Reading every Python, TypeScript and markdown file for its class names, member names and headings takes 3.4 s. Restoring
the whole saved graph, with every fact, edge and finding, takes 3.4 s too. So when a saved graph exists, reading names
first saves nothing; when it is missing, names alone give the trees but no rule marks, no links between practices and
no facts, which every view but the bare tree shows.

### (2) Opening one story

Of the 344 stories on this repository's story map that have scenarios:

| What the story's scenarios and steps reach through their edges | Stories | Median | 90th percentile | Most |
|---|---|---|---|---|
| Nodes inside the story (scenarios, steps, examples) | 344 | 19 | 41 | 505 |
| Classes (Clean Engineering) | 108 reach any (31 %) | 2 among those | 4 | 43 (Write Node Edit To Whiteboard) |
| Screens (UX) | 102 reach one | 1 | 1 | 1 |
| Aggregates (DDD) | none | | | |
| Spill: other classes one call away from those classes | 108 | 15 | 73 | 358 |

The person's estimate of 3-5 classes holds for the stories that reach code. Two things differ from it:

- **No aggregate here.** This repository's DDD model is the one in `test-area/pml-web`; CDD's own code has no domain
  model, so no story of the map reaches an aggregate.
- **The spill is not small once calls are followed.** A median story's classes call or are called by 15 other classes,
  and some by hundreds. Following only the edges that point back at the story's own classes keeps it small; following
  calls does not stop.

**Do a story's step edges reach its classes and screens without a whole read?** Read through `graph.load_files` with
only the story's files, they do: for *Show Story Explorer As Pane* (the story map, its scenarios file, the three model
documents its steps link to and `ux.json`), the steps' links came out as in the whole graph, 7 of 8 class names (the
eighth sits in a model document not given) and 15 of 15 screen interactions; for a story test in code with the modules
it imports, its 1 of 1 call into code. Each read took 8.5 s and about 215 MB, against milliseconds to open the story on
the graph held now.

Why 8.5 s: Stories reads the story map together with every scenarios file (`read_with`), 10,418 nodes and 4.7 s with
its rules even for "the map alone", and the rules run on every node read. Stories would have to learn to read one
story's scenarios file without the rest before a staged open could be fast.

Which files to read is the harder part:

- Links written in the source, as a step's markdown links to model documents and `ux.json`'s step links, name their
  far end by its path, so the files to read are known from the story's own files. Reading `ux.json` whole, one file of
  458 nodes, is the "whole fidelity at once" case and costs 0.04 s restored.
- Calls written in code are not. Only 536 of the 2,156 edges from a step to an operation (25 %) land in a module the
  story test imports. The rest are found by following the types the imported code returns and holds through more
  modules, and the operation is looked up in Clean Engineering's index of every member by name, narrowed by the
  imports (`CodeFile.reach_of`, `_in_reach`). On a partial read that index holds only the files read, so a story test
  that reaches code through an examples module needs that chain worked out file by file first.
- The other direction, which screens show a story or which tests prove a class, has no link written beside the story or
  the class: it needs the whole of `ux.json` (cheap) or every spec (BDD, 95,437 call edges, not cheap).

### (3) A node opened reads itself and its children

The explorer already sends one level and opens a branch in 0.00 s, on the graph held. Reading a node's children from
source when it is opened would replace a lookup that costs nothing with a file read and parse.

### (4) A whole fidelity at once

Where a fidelity lives in one or a few files this is the cheap and safe form of staging: UX's map is one file, DDD's
models a handful, the story map one. Clean Engineering's code fidelity is 2,198 Python and 902 TypeScript files, so
"the whole fidelity" there is the whole practice.

## What staged loading would save and cost

| | Save | Cost |
|---|---|---|
| Start, with a saved graph | nothing: the 3.4 s restore is in the background already, and names from source cost as much | |
| Start, without a saved graph | the first trees in seconds instead of 152-194 s, if practices are read in the order views ask, without their rules (see the recommendation) | rule marks and links arrive later |
| Opening a story | none: milliseconds now | 8.5 s with today's readers; perhaps 0.5-1 s once Stories reads one story's file alone and Clean Engineering follows a story test's imports without its whole index |
| Memory, a session that only views stories and screens | about 0.8 GB of the 1 GB a graph holds in the server (Stories 185 MB and UX 10 MB of it) | lost at the first validate, check or code view, which needs Clean Engineering whole (650 MB) and, for proving tests, BDD (160 MB); the kept worker holds the whole graph for the rules either way (1.6 GB) |
| Rules | none | 67 % of Clean Engineering's findings come from rules over the whole practice or every file; on part of the graph they would find false gaps (an operation "unused" because its callers are not loaded, a required link "missing" because its far end is not), so they would have to be marked not run until the practice is whole |

**The risk to node identity.** The graph joins nodes through links and path identities only
(`.claude/rules/graph-identity.md`). Staged loading keeps to that only if every edge's far end can be named before its
node is read:

- An edge holds its two nodes as objects (`Edge[Node]`), and every reader, rule and view walks `edge.child`. An edge to
  a node not yet read would need an end that is only an identity, and every reader would have to handle it, in Python
  and in the views.
- A node read later must get exactly the identity a whole read gives it. Identities hold the file, the parents' names
  and, for steps, a digest (`stories:When:<file>:<scenario>:15801073`); the reading that makes them would have to be
  the same in a partial and a whole read, or links break silently. The temptation, finding a not-yet-read class by its
  name, is the join the rule forbids: a name alone once linked a Python step to a TypeScript operation.
- For code calls the far end's identity is the result of type resolution across other files, so it cannot be named
  without reading those files: there is no identity to stage on.
- The refresh (`GraphBuild._read_again` drops and links again across practices), the change log's replay, the
  worker's answers (`GraphChanges`) and the saved graph's shape would all need a "partly read" state. That is most of
  `harness/graph`.

## Recommendation

Do not stage the graph's loading. Make the views load in stages instead, keep one graph per folder, and build practices
in the order views ask only when no saved graph can be used.

1. **The explorer and the Files app's graph view answer only what they show** (simplest change, biggest gain).
   `Graph.explorer_trees` and `Session.graph_trees` should find the listed files' nodes through the per-file index the
   graph already keeps (`NodesByFile`), walk up from those to each practice's root, and build entries only for the
   level sent; work out each file's path from the folder once, not once a node; and mark an entry from the findings its
   node holds rather than making a rule object for every node and rule. Saves 16.5-19.5 s on every Files app graph view,
   6.5-8.7 s on every Clean Engineering explorer call (18 s for every practice), and the 0.19-0.93 GB of rule objects a
   view leaves on each graph. This is the person's idea, "load what the person opens", applied where the graph pays
   for every node on every call. It changes `harness/graph/graph.py`, `explorer.py` and `node_filter.py` only, and keeps
   every identity as it is.
2. **One graph and one kept worker per folder, not per session.** Sessions working on the same folder, as the three
   kept now do, share the graph and its worker. Saves about 1 GB in the server and 1.4-1.85 GB per worker for each
   extra session: from about 6.6 GB to about 3.9 GB today. The Memory robot's card e7b35642083b holds this finding.
3. **Rule objects only where there is a finding**: the 242,511 rule objects restored, 118 MB, and those a view makes,
   made when a node's rules are first read for a finding, not for every node. The Memory robot's card holds this.
4. **When no saved graph can be used, read the practices in the order views ask and run the rules after**: Stories and
   UX first (Stories with every story file took 16.8 s here with its rules), then DDD, Clean Engineering and BDD, the
   links between them, then the rules, which the graph already knows how to owe and pay in the background (the rules
   not run, card 2cfa978669ca). The trees and the story editor then show in under 20 s instead of 152-194 s, marked as
   not yet checked. Only worth doing if a missing saved graph is common; a saved graph kept current by the catch-up's
   saves makes it rare.
5. **Restore in the order views ask** (optional, small): restore Stories and UX before Clean Engineering and BDD, so a
   story view after a start waits 0.5 s for its practices instead of 3.4 s.

After 1 to 3, the parts left are the ones staged loading could not fix either: the whole build when the saved graph is
missing, and the rules over the whole practice, which a change pays through the rule reach already.

## Found on the way

- The Files app's graph view takes 16.5-19.5 s for one file on every call, and the Graph app's Clean Engineering tree
  6.5-8.7 s on every call; reproduced on a restore of the main session's saved graph in a process of its own:
  `Graph.explorer_trees({"paths": ["harness/graph/graph.py"]})` and `Graph.explorer_trees({"practices":
  ["clean_engineering"]})`. Over the 1 s budget of a view; reported to the lead to queue.
- Restoring one practice from a saved file whose JSON has spaces after its separators took 13-73 s instead of 0.04-2.1
  s: `JsonPartsRead` meets thousands of decode errors, each scanning the text before it (`str.count`, `str.rfind`), and
  falls back. CDD always writes the file without spaces, so only a hand-made or other tool's file meets it.

## Scratch scripts

The measurements ran from the scratchpad's `staged` folder, removed when the card ended: `summary.py` (the saved graph
by practice), `restore.py` (a restore and the views' reads), `files_view.py` and `trees_mem.py` (the two views' time
and memory), `story_reach.py` (what each story reaches), `story_open.py` (`load_files` of one story's files).
