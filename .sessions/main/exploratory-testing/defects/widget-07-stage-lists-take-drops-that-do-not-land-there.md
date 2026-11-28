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
