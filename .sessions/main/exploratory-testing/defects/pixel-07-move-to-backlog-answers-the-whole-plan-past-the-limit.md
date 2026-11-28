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
