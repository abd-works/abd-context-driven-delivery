# pixel-02: `ticket.tag` and `ticket.edit_text` on a parent answer 143,039 characters, twice MCP's limit, because they still send the ticket whole with each child whole

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward On Session Board / Organize Ticket Hierarchy and See Work On Session Board. No scenario covers answer size; the promise is the size fix af30e8874.

**Module and class:** `space/kanban/ticket.py`: `Ticket.tag`, `Ticket.edit_text`, `Ticket.add_child`, `Ticket.pull_out`, `Ticket.reassign_parent`, `Ticket.create` return `Ticket` (whole), not `in_answer()`. `backlog_item.py`: `BacklogItem.start` and `start_under` do the same (see pixel-03 when measured).

**Severity:** blocks work. Claude Code refuses an MCP answer of this size (the #107 debug note shows 74,106 characters refused), so the agent that tagged or edited a parent never learns whether it worked.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941`, throwaway `CDD_HOME`, client header `X-CDD-Project: <work/repo>`.
2. `ticket.create {"title": "Big board ticket 002"}`, `ticket.edit_text` with a 2,000-character idea, `ticket.add_child` three times.
3. With about 150 tickets on the board, call `ticket.tag {"ticket": "big-board-ticket-002", "word": "big"}`.
4. Call `ticket.edit_text` on the same parent with the same 2,000 characters.

## Expected

af30e8874 made moves, close, archive and activate answer "with the ticket as the overview sends it ... so a plan-sized ticket stays under MCP's answer size limit"; `OverviewTicket` sends children by name, because "sent whole, each child would carry its own progress, stage work, and children, so a ticket two levels of children deep would triple the answer". The other ticket tools should answer the same way, under the 40,000 characters the spec holds the overview to.

## Actual

| Call | Seconds | Characters |
|---|---:|---:|
| `ticket.tag` on a parent with 3 children | 3.68 | **143,039** |
| `ticket.edit_text` on that parent | 2.18 | **143,039** |
| `ticket.add_child` (answers the child) | 3.58 | 35,365 |
| `ticket.pull_out` (answers the child) | 2.47 | 35,407 |
| `ticket.create` / `ticket.edit_text` on a ticket with no children | ~1.2 | 34,000-36,000 |

Each child is sent whole, 35,340 characters each; the parent also sends its 2,000-character text and `parent_choices`, a list of every ticket on the board (148 names, 3,579 characters), so even a childless ticket's answer grows with the board. A ticket with no children passes the limit through `edit_text` as soon as the plan is long, since the text comes back in the answer: `ticket.edit_text` on `big-board-ticket-070` with a 76,800-character plan answered **113,625 characters** in 2.39 s.

## Tier that should catch it

Unit (`kanban_tools_spec.py`): the size specs cover only `board.overview`, `move_to`, and `move_next`. One example per published ticket tool on a parent with children would catch every tool that does not answer `in_answer()`.

## Also seen by

## Triage (Mender)

**Confirmed**, severity **blocks work**. Reproduced in `C:\dev\_et\after-1-2-1\mender` (cdd server 8991, own `CDD_HOME`) on a smaller board, where the shape shows the same: `ticket.tag` on a parent with three children answered the parent whole with each child whole; the unit fixture in `space/kanban/kanban_tools_spec.py` (a parent holding a 76,800-character plan) measured 137,744 characters for `ticket.assign_chat`, `ticket.edit_text`, and `ticket.tag`.

**Flow B** (known area: the server tier and `kanban_tools_git_heavy_spec.py` call these tools through the MCP server). Failing unit examples first in a new description, "a card tool's answer", in `space/kanban/kanban_tools_spec.py`: it lists every published tool whose return names a ticket or a backlog item (`CARD_TOOL_CALLS`, plus `ticket.activate`, whose answer needs a real git checkout and is read in `ticket_work_heavy_spec.py`), and fails when a published card tool is missing from that table, when any answer carries idea text or a child sent whole, or when any answer reaches 40,000 characters. In this commit it covers the `ticket.*` tools; pixel-04 and pixel-07 widen it to `backlog-item.*`.

**Fix** - every published ticket tool answers `in_answer()` (the ticket as the overview sends it: no text, children by name): `ticket.create`, `ticket.assign_chat`, `ticket.add_child`, `ticket.pull_out`, `ticket.reassign_parent`, `ticket.edit_text`, `ticket.tag`, beside the moves, close, archive, and activate that already did. After the fix the sandbox's `ticket.tag` and `ticket.edit_text` (76,800-character plan) on the parent each answer 31,509 characters, the text left out.

Still large: what is left is the ticket's own `progress`, `stage_work`, and `parent_choices`, which grow with the session's path and the board; that is pixel-03's, which trims the overview's ticket and so every card answer with it.
