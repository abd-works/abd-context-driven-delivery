# Path identities: plan

Written for the card agreed in chat on 2026-12-07, put ahead of the rest of card d18804959547 because every edit, read
and link depends on how a node is found. Nothing is changed yet: this is the plan to approve first.

## The design

- **Story map and scenarios files hold names only.** No `<!-- id: -->` marks. A node's parent is given by where it is
  written: a story under its epic's heading, a scenario under its story's heading, a story's scenarios file under its
  epic's folder.
- **Each graph node keeps its local name**, the kebab case of its name, which must be unique among its siblings. Its
  parent is the node it hangs under by its edge.
- **The full identity is worked out on demand**: the parent's full identity, a slash, the local name, such as
  `author-story-maps/view-story-map/open-ai-chat-panel`. Nothing stores it except the files that point in from outside.
- **A step is named by its place in its scenario**, `…/open-ai-chat-panel/happy-path/step-3`, because a step's words
  change far more often than it moves, and two steps of one scenario can say the same words.
- **A rename is a move to a new full path.** Every node under it follows on its own, since its place under its parent
  is all it holds. Nothing inside the moved branch is written again.
- **Files that point in hold the full path**: `ux.json` screen links, story-test `# id:` and `// id:` comments, canvas
  positions, test results, board comments. A rename or move made through a CDD tool rewrites those references in the
  same change; the graph has every edge, so it knows which files. A rename made by hand in the markdown reads as a
  removal and an addition, and the next read names every reference left pointing at nothing, never drops it silently.

The full path is an exact key. It is never matched loosely against words, so the rule that graph nodes link only
through explicit links still holds.

## Where identities live today

Marks are written and read in more places than Stories:

| Area | What it does with identities now |
|---|---|
| `harness/markdown/identity_mark.py`, `harness/graph/minted_identities.py`, `saved_graph.minted_identity` | Write the `<!-- id: -->` mark and mint random identities for new parts. |
| `harness/graph/graph.py` (`nodes_with_identity`, `node_with_identity`) and `formats_share_identity.py` | Find a node by its identity, and the rule that nodes carrying one identity are one node across formats. |
| `harness/graph/node_lines.py` | Keeps a heading's mark when renaming. |
| Stories markdown: `map_reading`, `read_lines`, `scenario_file`, `markup`, `nodes`, `thin_slice`, `row_anchor`, `example_links`, the node-lines classes | Read each node's mark, write it back, write example rows with marks. |
| Stories edits: `opened_story_map.py`, `moved_in_graph.py`, `story_tree.py`, `test_runs.py` | Find the node to edit by its identity, mint identities for new nodes, record test results by step identity. |
| `source_code/identity_comment.py`, `stories/model/python/shared_story_file.py` | The `# id:` and `// id:` comments in story tests. |
| UX: `story_link.py`, `slice_links.py` | Screen links name a story or scenario by identity, a step by identity or by scenario and place. |
| DDD (`building_blocks`, `class_cards`, `graph_domain_map`), Clean Engineering (`markdown_class_model`, `code_read`, `graph_class_model`), BDD (`bdd_model`) | Classes, aggregates and contexts carry marks too. |
| `harness/whiteboard/whiteboard.py`, `harness/guidance/kept_document.py`, `space/session/idea_file.py` | Boards, kept documents and idea files carry marks. |

## How it would be done, one card at a time

Each card is a part that can be finished, tested and shipped by itself.

1. **The graph works out full paths.** Add the local name and the full path to `Node` (`local_name`, `path`), worked
   out from the parent edge, and a lookup by path (`node_at_path`). A sibling with the same local name is a violation
   the graph reports, never a guess. Nothing stops using marks yet.
2. **Stories finds nodes by path.** Every edit and lookup that goes by identity today (`_nodes_read_here`,
   `nodes_with_identity` in `opened_story_map`, `moved_in_graph`, `story_tree`, `test_runs`, example rows) goes by path.
   `MovedInGraph.renamed` and `moved_under` stop working out new ids by hand: the id follows from the parent and the
   name. New nodes stop being minted identities. A scenarios file's Story node hangs under the epic or sub-epic its
   folder is the path of (`story_tests/sell-books/take-orders/` is `sell-books/take-orders`), by a direct edge, so its
   scenarios and steps get full paths; today it has no parent edge and its path starts at the story.
3. **Links from outside hold paths, and moves rewrite them.** UX screen links, story-test comments, canvas positions,
   test results and board comments store the full path. A rename or move through a tool rewrites every reference the
   graph's edges name, in the same change. A read that finds a reference to a path nobody holds reports it by file and
   line.
4. **The marks come out of the files.** A migration turns each stored identity into its path in every referencing file
   first (this repository's `ux.json` and story tests, then pml's), then strips the marks from the story map, thin
   slice and scenarios files. `give_identities` is deleted, with the rule that every node carries a mark.
5. **The other practices** move to paths on the core node: DDD contexts and aggregates, Clean Engineering classes,
   BDD, boards, ideas. A class is already named uniquely by its module and name, so this may be smaller than it looks.

## Done

- **Card 1 (2026-12-07).** `Node.local_name` and `Node.path` on the core node, `PracticeNodes.node_at_path` and
  `duplicate_paths`, `EdgeIndex.direct_edge`. Schema types say `path: increments` (a folder of the parent) and
  `named_by: place` (a step is `step-2`), read through `PracticeSchema.declaring`, so a graph read back from
  `graph.json` works out the same paths. Spec: `harness/graph/node_path_spec.py`.

## What happens to the work already done

- Step 4 of card d18804959547, each edit writing only its own lines, stays as it is. The node-lines writers work from
  where a node is written, not from its mark. Only how they find the node changes, in card 2 above.
- Card 916c80a21834, two same-named stories under two sub-epics, is the sibling-uniqueness rule in another form: two
  stories of one name under different parents have different paths, so they no longer collide.
- Awl's work making `give_identities` mark scenarios files, and copying scenario identities into pml's story-test
  comments, would be replaced by card 4. Awl's fix keeping the story canvas render from stopping on a step with no
  identity is still needed.

## Decided (2026-12-07)

1. **Every practice moves to paths.** No identity clutters any markdown file, and all the logic that connects nodes
   lives in the core knowledge-graph node (`harness/graph`), not in each practice: the local name, the path worked out
   from the parent, the lookup by path, the sibling-uniqueness check, and the rewrite of references on a move. Card 5
   is no longer optional: each practice gives up its own marks and minting for the core's.
2. **Slashes separate the levels**: `register-and-install-toolsets/register-agent-toolsets/register-agent-toolsets/happy-path/step-3`.
   It reads like a file path to someone who does not program, and a path can be used as it stands in a REST-style call
   (`/stories/register-and-install-toolsets/...`).
3. **An increment is a top-level node of the model**, beside the epics, not under any epic: `increments/maybe-later`
   under the story map's root, the way `epics` are.
4. **A path goes through every level**: every sub-epic above a story is in its path. A shortened path lets two nodes of
   one name collide, and a duplicate name would break the identity.

## Progress (2026-12-07)

- **Card 2 done (4cb9e514c, 46c3491f8):** a story map edit finds every part by path (`read_path`), never by identity
  mark; a scenarios file joins the map's story by path alone (a story's own folder not counted); a rename of an epic,
  sub-epic or story moves its `story_tests` folder and renames the file named for it, and the graph reads again only
  the moved files. Stories and graph unit specs: 2517 pass. Shipped to dev with `cdd.restart`.
- **Still to do:** links hold paths and moves rewrite them (card 3); strip the identity marks and delete
  `give_identities`, `UnsavedIdentities` and KeptDocument's drop-by-mark (card 4); the code formats (Python,
  TypeScript, JavaScript story tests) still join the map by identity comment (`same_story`).
- The node-edit model, base node to specific nodes, is drawn at `harness/graph/.context/node-edit-model.drawio`.

## Card 3: every reference to a story node from another file

| Reference | Where it is kept | How it resolves now | What it becomes |
|---|---|---|---|
| Story test in code (Python, TypeScript, JavaScript) joined to the map | the `# id:` / `// id:` comment on each `story(...)`, `scenario(...)`, `test.describe` line: 845 comments in 100 files under `story_tests/` | `same_story` / `_same_scenario` in `story_map.py` (`StoryTestScenarios`), by identity | by path: the file's folders under `story_tests` give the epic and sub-epic, as for a scenarios file; a scenario by its kebab name under its story |
| UX screen link to a story, scenario or step | `ux.json` links, `[key](file#heading)`, or `[key](#identity)` for a node no heading holds; a step by its identity or its scenario plus `>N` place (`StoryLink`, `slice_links.py`) | heading first, identity for the rest (`StoryLink.found_in`) | `[key](#path)`, the node's full path; a step `.../step-2` |
| Test result of a step | the test runs record, each entry keeping the step's identity once reviewed (`test_runs.py`) | `node_with_identity` | the step's path |
| Design canvas row anchor | `id:` text ending each story explorer row (`render.answer_board_comment`) | identity on the graph | the row's path |
| Whiteboard and design canvas positions | `canvas.json` of a published version | by identity | by path |

A reference whose path nobody holds is reported with its file and line. A rename or move through a tool rewrites every
reference the graph's edges name, in the same change.

**Story tests in code, 2026-12-07:** they join the map by path (`same_story`, `story_path_in`), and a scenario by its
kebab name with an outline's `: ${...}` placeholder left out. Stories, UX and graph unit specs: 3295 pass. This
repository's own story tests are not all where their path says: the shared tier files (`*.story.shared.py`) hold
the stories of several sub-epics in one file, many stories have moved on the map since their tests were written, and
some describes add a mark to the story's name (`…, on this repository's real story map`). **Decided
(2026-12-07): they move.** Every story test sits in the folder of its story's path, the folder alone gives the path
(no path comment), a shared tier file that holds several sub-epics' stories is split into one file per sub-epic, each
with its own tier specs, and a describe that adds a mark to its story's name is renamed to the story's name.

Order: story tests in code first (the bulk, and this repository's own), then UX links, then test results, then canvas
anchors and positions.

**TypeScript UI story specs moved, 2026-12-07 (card 3b done):** every `*.story.ui.spec.ts` sits in the folder of its
stories' path, each top-level `test.describe` a story. `see-work-on-session-board.story.ui.spec.ts` split into
`show-tickets-on-board/`, `arrange-board-and-ticket-details/`, `check-cdd-server-health-on-board/` and the guidance
panel's `choose-and-hand-off-session/` (Restrict Actions To Active Session); `steer-ticket-sessions.story.ui.spec.ts`
into `open-ticket-sessions/`, `activate-and-move-ticket-sessions/`, `close-and-hand-off-ticket-sessions/`,
`maintain-tickets/` (Add and Start Backlog Item) and `organize-ticket-hierarchy/` (Split Ticket Into Child Tickets);
`validate-fidelity-outputs.story.ui.spec.ts` gave Open Validation Report to `read-violations-in-the-violations-window/`
and Fix, Comment On and Accept Report Violation to `act-on-violations-in-the-violations-window/`. The "with no chat
connected" and "with a chat connected" wrappers are gone: each scenario that needs a chat connects its own
(`connectChat` in `space/kanban/app/tests/story-ui.ts`, `FakeChat.start(request)`), and helpers two sub-epics share
moved to `story-ui.ts`. Describes marked "…, on this repository's real story map" and "…, by typing" carry the story's
name. Their `// id:` comments are gone. Playwright story-ui tier on the moved files: 166 pass. Stories no longer on
the map whose specs stay where they were: Choose Ticket Practices, Nest Backlog Items, Write Ticket Handoff, Choose
Action And Formats, Send Tile Action To Chat, Display Violations Band, Fold Epics And Sub-Epics.

**Card 3c, test results by path (2026-12-07):** a Test Result names its step and the scenario, story, sub-epic and
epic above it by path (`test_runs.py`), a reviewed run keeps its step's `path` in `results.json` (was `identity`), and
the end-to-end story tree and reports (`e2e_story_tree.py`, `report/*.ts`) pair a run's steps by path (`pathOf`).
Specs: `test_runs_spec`, `e2e_story_tree_spec`, `e2e_review_spec` 64 pass; the report's vitest specs were not run
(its folder has no node_modules), its TypeScript type-checks. **Still to do in card 3c:** UX screen links
(`story_link.py`, `slice_links.py`, `explorer_tree.py`), the design canvas's row anchors and kept positions
(`story_canvas.py`, `project_story_canvas.py`, `screen_walk.py`, `render.answer_board_comment`), and rename and move
tools rewriting every reference in the same change.

**Card 916c80a21834 (2026-12-07):** the three failures the merge from main (82235b384) left — two same-named stories
under two sub-epics refused on show, a renamed story or sub-epic not renamed in its scenarios file, and
`saved_graph_spec` counting an unchanged node's edges as changed — no longer fail: card 2's commits after the merge
(4cb9e514c, 46c3491f8, 19040dd71) find nodes by path. Stories model and graph unit specs: 1950 pass.

**Card 3c done (2026-12-07, d168a4180 and the commit after it):** UX screen links, the story explorer's rows and the
design canvas's kept positions name a node by its path (`[key](#path)`, `id:<path>`, an And step nested under the
step it continues, `.../step-1/step-1`); the published `graph.js` carries each Stories node's path, so a comment on a
reworded step is matched by it; the LERN canvas fixtures and the Story Demo JavaScript play stories and scenarios by
path (`// id:<path>` in a Story Demo module). A rename, move or removal through the Stories tools rewrites every link
from another practice's file to a path it changed, a node under a moved node included (`LinksFollowed`,
`links_followed_spec`): it finds the files by the Stories node's edges to other practices' nodes before the save,
rewrites each `](#old)` in the text the graph keeps, and reads those files again. Test results in `results.json` are
not on the graph and are not rewritten by a move.
