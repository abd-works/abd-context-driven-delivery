# Loading and writing rules: where each is stated and where it is proven

Card b58f0419ebef, 2026-12-18. Read-only research, no test was run. The five checks are those of the judge rubric "how nodes are loaded, edited and written" in [robot-brief.md](C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\robot-brief.md) (line 124).

Sources read: [story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md) (epic Load And Save Graph from line 2312, Record Graph Changes from line 2408, Write Edits To Active Formats from line 2716), the story tests under [map-work-into-knowledge-graph](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph), the specs beside [harness/graph](C:\dev\abd-cdd-graph-fixes\harness\graph), and the apps under [panel/apps](C:\dev\abd-cdd-graph-fixes\panel\apps). Where I name an app or practice without a finding, I did not read its code.

Verdict words: **stated and proven** (a story or scenario says it and a test checks the rule itself, by counting reads or calls), **stated, not proven** (said, but no test checks the rule, or a test checks only the result), **not stated** (no story or scenario says it).

## Summary

| Check | Verdict |
|---|---|
| 1. The tree is loaded once from the saved JSON, nodes and children only; the source is read again only when newer | Stated, not proven. The stories are one-line "Observed" notes with no scenarios. The code differs from the rule in two ways (see check 1). |
| 2. A leaf is loaded only when its parent is opened; only that leaf's JSON is refreshed | Stated and proven for Stories (scenarios file) and Clean Engineering (class file) in the Graph app. Not stated as scenarios. Not proven for DDD, UX, BDD, or for the leaf's saved JSON. |
| 3. One master format; the other formats are sent its changes; empty shells allowed | Not stated for node edits. The master exists only in format alignment, not in the edit path, which writes to the node's own format first. Empty shells are not stated. |
| 4. Every change stays in the log after one format holds it; catch-up by an agent through the node tools | Not stated, and contradicted. The log is trimmed once every format holds a change, and a format switched on later is caught up by `graph.synch`, a replay with no agent. |
| 5. An edit shows in the app at once, as soon as the log holds it | Stated and proven for the Story UI and the Knowledge Graph trees, but by a different rule: the app draws before the server answers. The server scenarios say the files are written before the answer, which is not the rule. |

## Does "Trim Change Log Once Every Format Holds It" contradict check 4?

Yes. [trim_change_log_once_every_format_holds_it_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\trim-change-log-once-every-format-holds-it\trim_change_log_once_every_format_holds_it_story.test.md) says, in its first scenario, that changes 1 to 5 are trimmed when the markdown and drawio formats have passed change 5 and the graph saves, and "the Change Log holds no change". The code does this: `Graph.trim_changes_to` in [graph.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph.py) line 3717 trims to the smallest of the saved position, what each active format has not written, and every position a format has held (`ChangeLog.held_positions`, [change_log.py](C:\dev\abd-cdd-graph-fixes\harness\graph\change_log.py) line 1201).

What this means for a format switched on later:

- A format that was active once and was then switched off keeps a position in the log, so the trim keeps what it missed. The scenario "Switching a caught-up format off keeps its place in the log" ([switch_format_on_and_synch_it_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\switch-format-on-and-synch-it\switch_format_on_and_synch_it_story.test.md)) states this.
- A format that was never active has no position, so it is caught up only from what the log still holds, which is nothing after a trim. It holds no earlier change, so a format switched on for the first time cannot be caught up from the log.
- Check 4 asks for every change to stay after one format holds it, so a later format can be caught up. The trim story says the opposite, and its scenario has no test file at all (the folder holds only the `.test.md`).

Resolution to choose: either the trim story is rewritten (the log keeps every change until the session ends, or until an agent has caught up each format the session may still switch on), or check 4 is narrowed to formats that have been active once. The first is what the person's rubric says.

## Check 1. The tree is loaded once from the saved JSON, nodes and children only; the source is read again only when newer

### Where it is stated

| Place | What it says |
|---|---|
| [story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md) line 2315, Reuse Saved Graph | "a load reads `.context/graph.json` instead of scanning when the saved graph already holds the requested practices on the same roots and nothing is newer than it" |
| line 2319, Rebuild Graph After Source Or Rule Changes | "a source file or a rule file newer than the saved graph makes the load scan the folder again" |
| line 2327, Load Only Edited Files | `graph.load_files` builds from only the named files and leaves the saved graph alone |
| line 2424, Save Change Into Split Saved Graph | a heading with no text, no scenarios |

These four stories have no link to a scenarios file. Nothing under `story_tests/` is named for them (no folder for Reuse Saved Graph, Rebuild Graph After Source Or Rule Changes or Load Only Edited Files). The rule "nodes and children only" and the rule "one practice's tree is its own file or folder structure" are stated nowhere.

### Where it is proven

| Test | Tier | Checks the rule or only the result |
|---|---|---|
| [graph_json_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_json_spec.py) "should load the saved json", "should reload the folder" | unit | Result: the class and manifest are held again. It does not count reads of source files. |
| [graph_current_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_current_spec.py) line 176 "held as saved, with nothing changed since" ("should run no build"); line 189 "with one file changed since" ("should run one refresh naming exactly that file") | unit | The rule: it counts builds and names the file refreshed. |
| [graph_opened_from_saved_file_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_opened_from_saved_file_spec.py) | unit | Counts the nodes, edges and rules it makes (line 91 patches the constructors), so it checks that opening makes each node once. It proves nothing about reading source. |
| [graph_load_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_load_heavy_spec.py) line 56 and 59 | heavy | Names of the hierarchy and a time budget of 6 seconds. Time only, no count of reads. |
| [graph_incremental_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_incremental_heavy_spec.py) | heavy | Result: a refreshed graph equals a fresh build. |
| [page_opened_by_names_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\page_opened_by_names_spec.py) line 117 | unit | The rule for Stories and Clean Engineering: "having read no code and no scenarios" and `times_searched == 0`. |

### The code, and where it does otherwise

- `load_json` opens a graph by names; the manifest ([graph_manifest.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_manifest.py)) decides what changed by hashing files, not by comparing file times with the JSON. The rubric's word "newer" is not what the code does. The story note at line 2319 says "newer", so the story and the code differ already.
- One file, `graph.json` ([saved_graph.py](C:\dev\abd-cdd-graph-fixes\harness\graph\saved_graph.py)), holds every practice. The spec at [saved_graph_restore_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\saved_graph_restore_heavy_spec.py) restores graphs of over 60 MB. The rubric's "tree is one file, its saved JSON is nodes and children only" is therefore not how it is saved: the saved graph keeps the nodes of every file opened before the save too ([graph_load_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_load_heavy_spec.py) docstring: "the nodes of the files opened before the save, a few thousand nodes").
- Not found in the code: a tree file per practice. The Knowledge Graph's tree is read through `graph.explorer_trees`; I did not find a saved-JSON-per-tree.

### Per practice

| Practice | Finding |
|---|---|
| Stories | Tree = the story map; proven by `page_opened_by_names_spec.py` line 117. |
| Clean Engineering | Tree = folders; proven by the same spec ("a folder of code as one to open"). The modules file is still to be made (noted in the rubric). |
| DDD | The bounded context map is the tree. Only [graph_reopened_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_reopened_spec.py) line 56 checks that DDD holds what the saving graph held; no read count. Not proven. |
| UX | Screens live in `ux/ux.json` (story map line 2722). The json is the tree and its source. No spec that reads fewer files on open. Not proven. |
| BDD | No tree file (rubric: noted, not failed). |

### Per app

| App | Finding |
|---|---|
| Knowledge Graph | Reads `graph.explorer_trees`; proven server-side (above). The client's tree tests ([explorer-trees.test.ts](C:\dev\abd-cdd-graph-fixes\panel\apps\guidance_panel\shared\graph\explorer-trees.test.ts), [tree-reading.test.ts](C:\dev\abd-cdd-graph-fixes\panel\apps\guidance_panel\shared\graph\tree-reading.test.ts)) were not read for read counts. |
| Story UI | Reads the story map through its own client ([story-map-client.spec.tsx](C:\dev\abd-cdd-graph-fixes\panel\apps\story_ui\story-map\story-map-client.spec.tsx)); I found no test that the story map is read once from saved JSON. Not checked. |
| Content Viewer, File Explorer | The File Explorer is drawn on the Knowledge Graph's trees and finds its open nodes by id ([open_nodes.py](C:\dev\abd-cdd-graph-fixes\harness\graph\open_nodes.py) docstring). Not checked beyond that. |

## Check 2. A leaf is loaded only when its parent is opened; only that leaf's JSON is refreshed

### Where it is stated

Nowhere as scenarios. [story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md) has no story that says opening a story loads its scenarios, or opening a class loads its members. The rule is carried by the card number in the docstring of `page_opened_by_names_spec.py` ("opens on names alone, ... a branch or a source it shows reads the files of that node", card 33c0429ed024) and by the story map line 2349 ("the file added read when a node of it is opened" appears only in a spec title in `graph_current_spec.py` line 349).

### Where it is proven

| Test | Tier | Checks the rule or only the result |
|---|---|---|
| [page_opened_by_names_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\page_opened_by_names_spec.py) line 145 "should show an opened story's scenarios, having read that story's file alone" | unit | The rule: asserts `read == [STORIES]`, exactly one file. |
| same file line 165, 170 "should show that class's members, having read its own file and the model document that cards it" | unit | The rule: counts files read. |
| same file line 195 "after one of its files changed ... should show what that file says now, having read it alone" | unit | The rule: it reads the changed file only. |
| same file line 205 "after files nobody opened were written, added and deleted ... having read none" | unit | The rule. |
| [graph_current_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_current_spec.py) line 290 "two story files changed since, and a chat's node load naming one of them" ("should read neither changed file before it answers") | unit | The rule, for a chat. |
| same file line 340 "one file added and another removed since" ("should run one refresh naming the file removed, ... the file added read when a node of it is opened") | unit | The rule. |

### Where the code does otherwise or the test is missing

- "Refresh that leaf's JSON alone" is not provable: the saved graph is one `graph.json`, not one JSON per leaf. The leaf's own JSON does not exist, so the rule has no code to prove. The stale refresh is per file through the manifest (`graph_current_spec.py` line 189).
- A leaf changed while the parent is shut: `page_opened_by_names_spec.py` line 205 covers "after files nobody opened were written", but only for Clean Engineering. No such case for a story's scenarios file.
- Only Stories and Clean Engineering are tested in that spec. DDD (a domain model document read when its context opens), UX (screen content) and BDD (spec files) have no read-count test.

### Per app

Knowledge Graph and File Explorer share the server calls `graph.explorer_branch` and `graph.source`, covered above. Story UI loads scenarios when a story opens? Not checked. Content Viewer: the source of a node is shown by `graph.source`, tested at `page_opened_by_names_spec.py` line 140 ("having read no other file for either").

## Check 3. One master format; the others are sent its changes; empty shells are allowed

### Where it is stated

| Place | What it says |
|---|---|
| [format_alignment.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\align\format_alignment.py) lines 11 to 28 (docstring) | The "leading format" or master of a fidelity: a missing format is rendered from the master, a conflict goes to the agent's decide pass, and the master it was last drawn from is kept in `session.json`. Tested in [format_alignment_spec.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\align\format_alignment_spec.py) and its heavy spec (not read). |
| [story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md) line 2716 "Each node writes its own lines in every format the session has active, from the change log" | No master: every active format is written from the log, equally. |
| [keep_node_edit_in_change_log_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\keep-node-edit-in-change-log\keep_node_edit_in_change_log_story.test.md) | The log is the record; no master. |

"Empty shell" (a scenario made in markdown gives the code an empty scenario with empty steps) is stated nowhere. The closest is "A format that holds no place of the node writes nothing and says so" in [incorporate_node_edit_into_every_format_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\incorporate-node-edit-into-every-format\incorporate_node_edit_into_every_format_story.test.md), which is the opposite case: nothing is written.

### The code

`PersistentNode.persist` ([persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py) line 1948) keeps the change in the log, makes it "in the node's own format" (the format the tool was called on, not the master), then writes it in "each other active format". So the edit path writes the node's own format first, not the master.

### Where the code does otherwise

- The master is two separate ideas: the alignment's master group (`GuidanceSelection.leading_group`), and the node's own format in `persist`. They are not tied.
- The rule [graph-identity.md](C:\dev\abd-cdd-graph-fixes\.claude\rules\graph-identity.md) keeps each format a separate editable source and says "do not propose collapsing formats into one leading source". A master format in the edit path must be worded as which format an edit is made in first, not as the only source; otherwise it contradicts that rule. This needs the person's ruling before a scenario is written.

### Tests

None for the edit path. `format_alignment_spec.py` proves the alignment rules, not that an edit goes to the master first.

## Check 4. Every change stays in the log after one format holds it; a later format is caught up by an agent through the node tools

### Where it is stated

- The trim story states the opposite (see the section above).
- [replay_change_log_on_load_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\replay-change-log-on-load\replay_change_log_on_load_story.test.md): "Changes after the saved position are replayed when the graph loads" through `change.replay_on(graph)`. It is a replay with no agent.
- [switch_format_on_and_synch_it_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\switch-format-on-and-synch-it\switch_format_on_and_synch_it_story.test.md): "Switching a format on writes every change it missed", by `graph.synch()`, with no agent.
- The one scenario with an agent: "An agent's synch fixes each line left to fix and runs the touched specs" in [incorporate_node_edit_into_every_format_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\incorporate-node-edit-into-every-format\incorporate_node_edit_into_every_format_story.test.md). It covers only the lines a move left to fix, not the whole catch-up of a format. It is the model for what the rubric asks.

### Where it is proven

| Test | Tier | Checks the rule or only the result |
|---|---|---|
| [switch_format_on_and_synch_it_story.test.py](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\switch-format-on-and-synch-it\switch_format_on_and_synch_it_story.test.py) | unit | One scenario only ("A synch that fails leaves the format red", line 136). |
| [switch-format-on-and-synch-it.story.ui_e2e_spec.py](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\switch-format-on-and-synch-it\switch-format-on-and-synch-it.story.ui_e2e_spec.py) | e2e | The hand-edit scenarios; the badge colours. The scenario "Switching a format on writes every change it missed" has no example in either file. |
| [replay_change_log_on_load_story.test.py](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\replay-change-log-on-load\replay_change_log_on_load_story.test.py) | unit | Replay; not an agent. |
| [graph_synch_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_synch_spec.py), [change_log_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\change_log_spec.py), [graph_replay_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_replay_heavy_spec.py) | unit and heavy | Blind write of the waiting changes in order. Not read line by line. |
| Trim | none | No test file for the trim story. |

### The code

`GraphSynch.answered` ([graph_synch.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_synch.py)) writes every change waiting to every active format in turns. `ChangeLog.trim_to` drops answered changes. Neither involves an agent. A move such as scenarios to a new story with the old story deleted is replayed change by change with no judgement.

### Per practice

Same code for every practice; the story evidence line says "Observed for Stories markdown and the Story UI; every other practice and format is Intended".

## Check 5. An edit shows in the app at once, as soon as the log holds it

### Where it is stated

- [keep_node_edit_in_change_log_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\keep-node-edit-in-change-log\keep_node_edit_in_change_log_story.test.md) scenario 1: "the story map answers with the story *Add One Book* at once", after "the change log holds the rename".
- The outline "A single node edit answers the person before its drawings are drawn": "the change log holds the rename before the view answers" and "each markdown and code file holds the rename before the view answers". This second line differs from the rubric: the answer waits for the markdown and code files.
- Code ([persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py) line 1948 docstring): "Every file but the drawings is written before the edit is answered". The graph's own JSON save is put off ("an edit never waits for graph.json", [change-log-persistence-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\change-log-persistence-model.md) line 142).

### Where it is proven

| Test | Tier | Checks the rule or only the result |
|---|---|---|
| [keep-node-edit-in-change-log.story.server_heavy_spec.py](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\keep-node-edit-in-change-log\keep-node-edit-in-change-log.story.server_heavy_spec.py) lines 503 to 585 | heavy | Per practice (Clean Engineering class, DDD aggregate, BDD spec, UX screen): "answers within a second", "answers with the renamed node", "writes the rename in the change log". Time and result, no check of the order between log and files. |
| [keep-node-edit-in-change-log.story.ui.spec.ts](C:\dev\abd-cdd-graph-fixes\story_tests\map-work-into-knowledge-graph\record-graph-changes\keep-node-edit-in-change-log\keep-node-edit-in-change-log.story.ui.spec.ts) lines 98 and 124 | e2e (Playwright) | Stories only: a story renamed and a step edited from the Story editor. |
| [drawn-edits.test.ts](C:\dev\abd-cdd-graph-fixes\panel\apps\guidance_panel\shared\graph\drawn-edits.test.ts) lines 281 to 340 ("should draw the second edit at once", "should send the second edit only once the first has answered") | app tier (vitest) | The rule for the Knowledge Graph and File Explorer trees: an edit is drawn before its answer, and says Saving, Saved or Not saved. |
| [story-map-client.spec.tsx](C:\dev\abd-cdd-graph-fixes\panel\apps\story_ui\story-map\story-map-client.spec.tsx) lines 103, 224, 805, 816 | app tier | The rule for the Story UI: "should show the new name the moment it is entered, before the rename answers". |
| [files-graph.spec.ts](C:\dev\abd-cdd-graph-fixes\panel\apps\guidance_panel\shared\files\files-graph.spec.ts), [chosen-nodes.test.tsx](C:\dev\abd-cdd-graph-fixes\panel\apps\content_viewer\chosen-nodes.test.tsx) | app tier | File Explorer and Content Viewer draw on the same trees; not read line by line. |

### Where the code does otherwise

- The apps draw before the server answers, so before the change log holds the edit, then put the node back on failure ("should show the story where it was again when the save fails"). The rubric's moment, "as soon as the log holds it", is later than the client's draw and earlier than the files written. The scenarios and tests have no step for the moment the log holds the change.
- The server answers only after the markdown and code files are written (above). Scenario Outline "A single node edit answers the person before its drawings are drawn" states this and measures it at 1 second. If the rubric is read strictly (no wait for any format), this is a violation of check 5 for the node tools and for an agent's call.
- Only Stories has a browser test. Node editor, DDD, BDD, UX and Clean Engineering have server timing only.

## Scenarios and tests proposed to add

Each proposal names the story to put it under and the tier.

1. Reuse Saved Graph, Rebuild Graph After Source Or Rule Changes, Load Only Edited Files, Save Change Into Split Saved Graph: write the scenarios file for each story (new folders under `story_tests/map-work-into-knowledge-graph/load-and-save-graph/`). Scenarios:
   - A practice's tree opens from the saved JSON with no source file read (unit; count reads as `page_opened_by_names_spec.py` does).
   - The tree's source is read again when its hash differs, and not when it is the same (unit; `graph_current_spec.py` line 176 and 189 already do this, so link them to the scenario).
   - The saved JSON of a tree holds nodes and children only, none of a leaf's content (unit; count the nodes kept).
   - One scenario outline over the practices: Stories, DDD, UX, Clean Engineering (BDD marked "no tree file yet").
2. A new story "Open Leaf When Its Parent Opens" with scenarios for a story's scenarios file, a class's members, a bounded context's domain model document, a UX screen's content, a BDD spec's file: opening the parent reads that file only (unit, extend `page_opened_by_names_spec.py` to DDD, UX and BDD); a leaf file changed while its parent is shut is read again only when the parent opens (unit); a leaf whose JSON is out of date refreshes that JSON and no tree and no other leaf (needs the split saved graph of item 1 first).
3. A new story "Make Edits In The Master Format First" with: an edit goes to the master format of its fidelity first and then to each other active format (unit, count the order of writes); a scenario made in markdown gives the code an empty scenario with empty steps (unit); a format with no place of the node writes nothing (already there). The person must first rule on the conflict with [graph-identity.md](C:\dev\abd-cdd-graph-fixes\.claude\rules\graph-identity.md).
4. Rewrite "Trim Change Log Once Every Format Holds It" and add "Catch Up A Format Switched On Later": the log keeps a change after every active format and the saved graph hold it; a format switched on for the first time is caught up from the log by an agent through the node tools, and the agent decides a move that deletes an old story (an agent-tier spec, one per practice; today only a scenario for the lines a move left to fix exists); a format with no position still gets every change (unit, the missing case in `change_log_spec.py`). The trim scenario file needs a story test (`.test.py`) either way.
5. Keep Node Edit In Change Log: add a scenario that the app shows the edit as soon as the log holds it, before any format is written (unit with a fake format that waits, check the order: log first, answer next, files after); make the strict reading explicit or change the outline that says the files are written before the view answers. Add browser tests for the DDD, UX, BDD and Clean Engineering views, and for the File Explorer and Content Viewer apps (app tier is enough).
6. Switch Format On And Synch It: add test code for "Switching a format on writes every change it missed" and the badge outline (the scenarios exist in the `.test.md`, and the e2e spec has only the badge outline at line 161 and the hand-edit scenarios).

## Largest gaps, in order

1. Trim Change Log Once Every Format Holds It contradicts check 4 and has no test; a format never switched on before cannot be caught up from the log, and the catch-up is a blind `graph.synch`, not an agent through the node tools.
2. Load And Save Graph has four stories with no scenarios; the saved graph is one `graph.json` of nodes of every opened file, not a tree of nodes and children with a JSON per leaf, so checks 1 and 2 have no scenario and the leaf's own JSON does not exist.
3. No master format in the edit path (`persist` writes the node's own format first), no empty-shell scenario, and the server answers only after the markdown and code files are written, which is later than check 5 allows.
