# Judge themes: graph-fixes

The kinds of fault the judges of this session found. Builders and judges read this before their first step. Each entry says what was done wrong, where it was seen, and what to do instead.

Evidence names the card judged and where the fault was. The judges' reports are in the lead chat (5d0a76f1-d9f9-4def-abf0-a94850db0fdb), as the review summary step on each card.

## 1. Half of a move

- **Wrong behaviour:** logic was moved to the base while its timer, its loop or its store change stayed in the app. The app and the base then both acted, and a pane read the graph twice.
- **Evidence:** card 05442bf164bf, first judge: `panel/apps/guidance_panel/shared/files/chosen-nodes.ts`, `files-graph.ts`, `panel/apps/knowledge_graph/explorer/explorer-filter.ts`.
- **Don't:** move a function and leave what drives it behind.
- **Do:** move the whole thing. Then search the app for `setTimeout`, `setInterval`, `focus`, `visibilitychange`, `.store.change`, `JSON.parse` and the route's name, and say in the report what each remaining hit is.

## 2. One mechanism written twice

- **Wrong behaviour:** a second loop that holds a call, and a second list of failures, were written beside the base's. The copy kept asking on a hidden window after the first had stopped, and the base's failure list came to import its limits from an app file.
- **Evidence:** card 05442bf164bf, first judge: the held call written again in an app. Card b4ff53a63098, judge of 2026-12-18: `FailureFixes` and `FilesNotices` in `panel/apps/guidance_panel/shared/files/` beside the base's `PageFailureList`; `panel/apps/guidance_panel/shared/page-failures.ts` line 5.
- **Don't:** write a loop that holds a call, reads in turn, backs off or pauses on a hidden app, or a list that counts, limits and dismisses, without looking in the base first. Don't leave the old one in place when the base's replaces it. Don't let a base file import from an app.
- **Do:** build on `harness/installation/templates/typescript/cdd-browser-api.ts` (`HeldCall`, `ReadInTurn`, `ServerProgress`) and `cdd-page-failures.ts` (`ChatToldFailures`, `PageFailureList`). When the base's replaces an app's, delete the app's logic and constants in the same change and move to the base any constant it needs. Check: search `harness/installation/templates/typescript` for `from '@guidance-panel` and `panel/apps`; no hit.

## 3. An app class that extends a base class

- **Wrong behaviour:** app classes sub-classed base classes to add what the app needed, so each app had its own variant of the base's behaviour.
- **Evidence:** card 05442bf164bf, second judge: `GraphFailures`, `FramingPage` and the Kanban's `PageFailures`. Fixed in a25f0cbde and 717b76f12.
- **Don't:** write `class X extends <a base or practice class>` in `panel/apps` or an app's source.
- **Do:** hold the base class and give it what the app needs through its constructor. Check: search `panel/apps` and `space/kanban/app/src` for `class \w+ extends`; every hit is a `Component`, an `Error`, a test fake, or a hand-written class that sub-types or wraps a generated client.

## 4. A call still out when the app closes

- **Wrong behaviour:** stopping a read did not cancel the call already sent, so a closed pane changed its model and started another read when the answer came.
- **Evidence:** card 05442bf164bf, second judge: `panel/apps/guidance_panel/shared/files/session-comments.ts`.
- **Don't:** stop a loop by a flag alone.
- **Do:** pass the `AbortSignal` of `HeldCall.stop` to the call and drop its answer. Check: a test that closes the pane with a call out and counts no change and no further call.

## 5. A join by how a name ends

- **Wrong behaviour:** a file was matched by the end of its path, so two files of one name in two folders were taken for the same file.
- **Evidence:** card 05442bf164bf, first judge: `pathOf` and `changedBy` in `chosen-nodes.ts`. Removed in card b4ff53a63098.
- **Don't:** compare with `endsWith('/' + file)` or by a file's name alone.
- **Do:** compare the whole path from the project with `===`, as Python names each node's file. Check: search non-test app code for `endsWith(`; every hit is a check of a file type.

## 6. A test that cannot fail

- **Wrong behaviour:** "nothing more happened" was proven by one turn of the event loop, by a region missing from an unmounted pane, or by counting one route while another did the work. The tests passed with the fault in place.
- **Evidence:** card 05442bf164bf, first and second judge: tests of the return to the window and of the held call.
- **Don't:** assert that nothing happened without moving time, and don't loosen a test to make it pass.
- **Do:** use fake timers moved past every wait and an exact count of every kind of call. Tell the lead, with the reason, when a test had to be loosened.

## 7. Work a server keeps doing for nobody

- **Wrong behaviour:** a call that waits for news read whole files on a timer while nobody had changed anything.
- **Evidence:** card 05442bf164bf, second judge: the wait on `session.graph_changes_after`.
- **Don't:** read a file whole to learn whether it changed.
- **Do:** compare its modification time and size first, and read only what differs.

## 8. Documents left behind

- **Wrong behaviour:** files and classes were deleted or moved, and lines of the context documents still named them where they were. A reader believed the Knowledge Graph still loaded the graph by itself. Three judges in a row found this, so the earlier instruction was not specific enough.
- **Evidence:** card 05442bf164bf, both judges. Card b4ff53a63098, judge of 2026-12-18: `.context/cdd-architecture-exceptions.md` lines 45-49 and 160 (`graph-load.ts`, `load-status.ts`, `explorer-filter.ts`, `pathOf`); `space/guidance_panel/.context/files-app-model.md` line 27 and `module-context.md` line 17 (`shared/files/chosen-rules.ts`). Corrected in de7a36a69.
- **Don't:** report a card whose commits delete, move or rename a file or class without searching the documents for its name.
- **Do:** for each such name, run a search of `.context/` and every module's `.context/` (`git grep -n "<name>" -- "*.md"`), correct each line in the same commit, and list in the report the names searched and the hits corrected.

## 9. Reads on a timer and on a return to the window, in the Kanban

- **Wrong behaviour:** the Kanban reads its board every two seconds and on every return to the window, where every other app reads only when the graph changed. This was there before the refactor and is no card's fault.
- **Evidence:** card b4ff53a63098, judge of 2026-12-18: `space/kanban/app/src/kanban/board/board-reader.ts`; `board-page.ts` lines 139-140.
- **Don't:** add a timer or a `visibilitychange` read to any app.
- **Do:** leave the Kanban's as they are until the board's increment; name them in a report when a card touches those files.

## 10. A test moved, its name left in the comments that point to it

- **Wrong behaviour:** a test file was deleted or moved, and comments in story tests that say where a step is proven kept the old file name. A reader looking for the proof of those steps finds no such file.
- **Evidence:** card 48669ed1404d, judge of 2026-12-18, commit 431a1d297: `story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit-node-in-practice-explorer/edit_node_in_practice_explorer_story.test.py` lines 279, 305 and 331 name the deleted `node-graph-view.test.tsx`.
- **Don't:** move or delete a file and search only the `.md` files for its name.
- **Do:** run `git grep -n "<old file name>"` over every file, comments included, and correct each hit in the same commit. This extends entry 8 from documents to code comments.

## 11. A check that knows only some of the names

- **Wrong behaviour:** an overlay check for a store of nodes in an app knew some node types and not others, so one store passed unreported and was on no exceptions list. Someone relying on the check believed the app kept no such store.
- **Evidence:** card 48669ed1404d, judge of 2026-12-18: `panel/apps/guidance_panel/shared/files/files-state.ts` line 90 (`members: Record<string, NodeSourceData[]>`), filled by `file-members.ts` line 38; `cdd_guidance/patterns/cdd_architecture/layer_facts.py`.
- **Don't:** report a new check as complete after running it only on the cases it was written from.
- **Do:** search the code by hand for the fault the check names (`git grep` for the stores, timers or calls), compare with what the check reports, and add a failing example for each one it missed.
