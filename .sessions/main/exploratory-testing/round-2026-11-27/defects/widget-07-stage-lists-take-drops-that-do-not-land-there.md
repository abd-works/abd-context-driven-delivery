# widget-07 A stage's list lights up for a parent card or a child row, but the card never lands there

**Title** - On the board, every stage's list accepts a parent's card and a child's row as drop targets; dropping a parent fails with the raw `ParentMovesWithChildrenError`, and dropping a child's row on Specification only pulls it out, leaving its card in Discovery.

**Charter** - theme 3, drops in any column. **Tester** - Widget.

**Story** - Organize Ticket Hierarchy, "Pull a child out of its parent" (the person: "user needs to drag the card outside the parent") and "Move a pulled-out child like any ticket"; Maintain tickets, drop a card in any column. No scenario drops a parent on a stage, or a child's row on a different stage.

**Module and class** - `space/kanban/app/src/kanban/board/board-columns-view.tsx` `StageListView` (`accepts` is "not already here", with no check that the ticket is a parent) and `DropZoneView.dropped` (`ticket?.isStacked` -> `leaveParent` -> `pullOut()`, ignoring which list it was dropped on); `ticket/card-drag.ts` `leaveParent`. Python's `Ticket.drop_targets` speaks only for the Backlog and Complete, so the page has nothing from Python for the stages.

**Severity** - misleading message.

**Steps** (board from the build on 8932 with the cdd server on 8931, `CDD_HOME` and `BOARD_PROJECT` set to the sandbox; Playwright `w-drive.mjs` in `C:\dev\_et\after-1-2-1\widget\build\space\kanban\app`)
1. Backlog parent Checkout flow with three children; `backlog-item.start {"backlog_item":"Checkout flow"}`.
2. Drag the Checkout flow card by its top edge onto Specification's In progress list.
3. Drag the Card form row (`[data-child=card-form]`) out of Checkout flow's card onto Specification's In progress list.

**Expected** - A list that will not take the card is not shown as a drop zone ("Only a list that would change where the card is accepts it", comment on `DropZoneView`), and a card dropped on Specification is in Specification, or the page says why not in the board's own words.

**Actual** - Step 2: the list accepts the drop, `POST /api/ticket/checkout-flow/move-to {"stage":"Specification"}` answers 502 and the page shows `cdd ticket.move_to failed: ParentMovesWithChildrenError: checkout-flow has child tickets; a parent moves only with its children`. Step 3: `POST /api/ticket/card-form/pull-out`, and the board shows `Discovery: Checkout flow.Card form | Checkout flow - 3 children ...`; nothing reaches Specification.

**Tier that should catch it** - unit (`ticket-client.spec.ts` / a board-columns view test over a parent and a stacked child dragged onto another stage).

## Triage (Mender)

**Confirmed from the code and the report**, severity **misleading message**. I did not drive the page in a browser (the sandbox board build and Playwright were not set up for Mender); the defect is in what the page decides, which the board-page specs reach without a browser: `StageListView.accepts` was "not already here" for any ticket, and `DropZoneView.dropped` only pulled a stacked child out whatever list it landed on. Python's `Ticket.drop_targets` named no stage, so the page had nothing from Python to go by.

**Flow B** (known area: `ticket-client.spec.ts` runs the page's clients against a real cdd server, and the Organize Ticket Hierarchy Playwright spec drags rows and cards). Failing examples first: `space/kanban/kanban_spec.py` "should take every column as a place to drop it, in the board's order", and three in `space/kanban/app/src/kanban/ticket/ticket-client.spec.ts` (a parent lights no stage's list nor a card in another stage; a stacked child lights another stage's list but not its own; a child's row dropped on Specification lands there, pulled out).

**Fix** - Python speaks for every column: `Ticket.drop_targets` now names the Backlog, each stage unless the ticket has children (a parent moves only with them), and Complete as before, in the board's order. The page asks only that: `TicketDrops.acceptsInStage` (Python allows it and it is not already in that list), `TicketDrops.dropInStage` (a stacked child is pulled out, or Alt-dragged off its parent, then moves into the list when it lands somewhere new), and `canDropAbove` uses `canDropOn` for every other column, so a parent is no longer offered a card in another stage. `StageListView` uses both; a child's row dropped on its own list is still only pulled out, as "Pull a child out of its parent" expects. `kanban_tools_git_heavy_spec.py`'s two drop-target examples now expect the stages too.

Still to run: the e2e Playwright story specs (`*.story.ui.spec.ts`) for Organize Ticket Hierarchy and Maintain tickets, at the end of the round.

**E2E run (Mender, after the fix)** - `npx playwright test --project=story-ui organize-ticket-hierarchy maintain-tickets`: 34 passed, 1 failed, `organize-ticket-hierarchy.story.ui.spec.ts:203` "Refuse to move a parent by hand". That spec drags the parent onto Specification and waits for the raw `ParentMovesWithChildrenError` toast, the very message this defect reports; now the list does not take the drop, so no call is made and no toast shows, and the card stays in Discovery as the scenario's Then says. The spec is under `story_tests/`, outside `space/kanban/`, so I did not change it: it should check that Specification's list is not lit as a drop zone while the parent is dragged (`.card-list.is-drop-zone`) and that checkout-flow stays in Discovery, without the toast. Its owner (the lead, or Mender if handed the file) makes that change.
