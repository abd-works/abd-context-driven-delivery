# widget-06 A parent with open children closes through ticket.close, or by a drop above a closed card, though the board says a parent waits for its children

**Title** - `ticket.close` on a parent whose children are all open, and `ticket.move_before` of that parent above a closed ticket, both close the parent at once; its children stay open in Discovery as cards of their own, while the closed parent in Complete still lists them, so each child shows twice.

**Charter** - theme 3, starting work from the Backlog and the board at once (parent tickets that move with their children; drops in any column). **Tester** - Widget.

**Story** - Move work forward on session board / Organize Ticket Hierarchy and Maintain tickets (drop above a closed card closes it, 020e7a512). No scenario closes a parent with open children.

**Module and class** - `space/kanban/ticket.py`: `Ticket.drop_targets` withholds Complete from a parent with open children ("A parent waits for its children, since it moves only with them"), and every stage move calls `tree.refuse_moving_a_parent()`, but `Ticket.close` never checks children, and `TicketMoves.move_beside` calls `ticket.close([])` for a closed `other` before its own `refuse_moving_a_parent()` line.

**Severity** - wrong result.

**Steps** (sandbox `C:\dev\_et\after-1-2-1\widget`, cdd server 8931, MCP with `X-CDD-Project` = `work\repo`)
1. Backlog parent Checkout flow with children Address form, Card form, Gift wrap; `backlog-item.start {"backlog_item":"Checkout flow"}`.
2. Either `ticket.close {"ticket":"checkout-flow","leaving":[]}`,
   or `ticket.create {"title":"Order history"}`, `ticket.close {"ticket":"order-history","leaving":[]}`, then `ticket.move_before {"ticket":"checkout-flow","other":"order-history"}`.
3. `board.show`.

**Expected** - Refused with `ParentMovesWithChildrenError`, as `move_to`, `move_next` and a cross-stage `move_before` are, and as `drop_targets` implies by offering no Complete. (Or, if closing a parent should close its children, they close with it.)

**Actual** - Both calls answer success. The board shows `Discovery: address-form | card-form | gift-wrap` as cards of their own and `Complete: checkout-flow{address-form,card-form,gift-wrap}`; checkout-flow's record is in `.sessions/_complete/`.

**Tier that should catch it** - unit (kanban / organize-ticket-hierarchy domain spec: close a parent with open children); `ticket-client.spec.ts` checks only the page's `canDropOn`.

**On the page** (board served from the build on port 8932, read through Playwright): Discovery lists `Address form | Card form | Gift wrap` as cards, and Complete lists `Checkout flow - 3 children | Address form | Card form | Gift wrap` - the same three tickets drawn in both columns. widget-05 draws the same way for one child.

## Triage (Mender)

**Confirmed**, severity **wrong result**. Reproduced in `C:\dev\_et\after-1-2-1\mender` (cdd server 8991): after starting Checkout flow with its child Address form, `ticket.move_before checkout-flow above the closed order-history` answered success, and the board drew `Discovery: address-form` and `Complete: checkout-flow{address-form}`. `ticket.close` goes the same way (`move_beside` calls it).

**Flow B** (known area: `ticket_work_heavy_spec.py` and `kanban_tools_git_heavy_spec.py` close tickets for real; the Organize Ticket Hierarchy story tests run parents). Failing unit examples first in `space/kanban/kanban_spec.py`, "a ticket that is the parent of an open child" (close refused, drop above a closed ticket refused, stays open; closes once its child has).

**Fix** - the rule is on the ticket's tree, so every way of closing meets it: `TicketTree.refuse_closing_before_children` (raising `ParentMovesWithChildrenError`), called first in `Ticket.close`, which `TicketMoves.move_beside` (a drop above a closed card) and `move_next` out of the last stage go through. `TicketTree.waits_for_children` is the one answer to "is a child still open", which `Ticket.drop_targets` now asks instead of its own copy. After the fix both calls answer `ParentMovesWithChildrenError: checkout-flow has child tickets; a parent moves only with its children` and the board keeps `Discovery: checkout-flow{address-form}`. A parent whose children are all closed still closes, as `drop_targets` offers.
