# pixel-07: Moving a ticket with a long plan into the Backlog answers the backlog item with its whole text, 78,697 characters, past MCP's limit

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward On Session Board / Steer Ticket Sessions (a ticket dragged into the Backlog keeps its folder). No scenario covers answer size; the promise is af30e8874.

**Module and class:** `space/kanban/ticket.py` module function `in_answer(moved)`: "a ticket as `Ticket.in_answer` sends it, a backlog item as it is". The backlog item's `text` data field is sent whole. Reached from `ticket.move_to` (stage `Backlog`) and `ticket.move_previous` out of Discovery.

**Severity:** blocks work. This is the failure af30e8874 fixed for moves between stages ("a plan-sized ticket stays under MCP's answer size limit, so the agent that moved the ticket could not read what came of it"), still there for the move into the Backlog.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941`, throwaway `CDD_HOME`, header `X-CDD-Project: <work/repo>`, board of about 150 tickets.
2. `ticket.edit_text {"ticket": "big-board-ticket-070", "text": <"A plan line that a robot wrote for this ticket.\n" x 1600, 76,800 characters>}`.
3. `ticket.move_to {"ticket": "big-board-ticket-070", "stage": "Backlog"}`.

## Expected

The move answers without the idea text, as `move_to` into a stage does (`kanban_tools_spec.py` "should leave the text out of move_to's answer"), and under 40,000 characters.

## Actual

78,697 characters in 2.35 s: keys `title, last_activity, path, column, ticket, parent, is_stacked, children, parent_choices, text`, `text` 76,799 characters. Claude Code refused 74,106 characters in #107, so the agent that moved the ticket gets an error instead of the result, though the move happened.

## Tier that should catch it

Unit (`kanban_tools_spec.py`): the "ticket whose idea file is long, moved" context checks `move_to` Specification and `move_next` only; one more example with `stage="Backlog"` (and `move_previous` from Discovery) would fail.

## Also seen by

## Triage (Mender)

**Confirmed**, severity **blocks work**. Reproduced in `C:\dev\_et\after-1-2-1\mender` (cdd server 8991): a ticket holding a 76,800-character plan, moved into the Backlog, answered the backlog item with its whole text. The same was true of every `backlog-item.*` tool that answers an item (create, edit_text, move_before, move_after, nest_under, leave_parent): the unit fixture measured about 79,000 characters for each.

**Flow B** (known area: the server tier runs these tools through the MCP server). Failing first in "a card tool's answer" (`space/kanban/kanban_tools_spec.py`): `ticket.move_to` into the Backlog, `ticket.move_previous` out of Discovery, and every `backlog-item.*` tool that answers an item, with the published-tool check now over every tool (no prefix filter), so any new tool answering a ticket or an item must be in the table and answer trimmed.

**Fix** - a backlog item has its trimmed form too: `BacklogItem.in_answer()` answers an *AnsweredBacklogItem*, the item whole (so the board page can draw and select it) but for its text, left out, and its children, by title. Every published tool answering an item answers it, and the moves answer `moved.in_answer()` on either kind of card, so the module function `in_answer(moved)` in `ticket.py`, which sent an item as it is, is gone. `kanban_tools_spec.py`'s "should show the item in the Backlog with its text" now reads the text from the board, and a new example says create answers the item with its text left out. After the fix the sandbox's move into the Backlog answers 301 characters, `text` empty.
