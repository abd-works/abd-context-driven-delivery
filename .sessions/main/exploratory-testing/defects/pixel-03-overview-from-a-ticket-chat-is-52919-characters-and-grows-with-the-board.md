# pixel-03: `board.overview` read from a ticket's own chat is 52,919 characters, past the 40,000 its spec holds it to, and still grows with every ticket on the board

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward From Chat Bar (the chat bar reads the overview every turn). No scenario covers its size; the promise is in `Board.overview`'s docstring and `kanban_tools_spec.py`.

**Module and class:** `space/kanban/board.py` `BoardOverview.active` -> `space/kanban/ticket.py` `OverviewTicket` (sends `parent_choices`, `progress` with full commands, `stage_work`, `prompts`, `new_chat_link`).

**Severity:** wrong result. Not yet refused by Claude Code on this board, but past the budget the code promises, and nothing stops it growing.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941`, throwaway `CDD_HOME`; project `work/repo` with about 150 tickets (100 top-level, 50 children), ideas of 2,000 characters.
2. `ticket.activate {"ticket": "big-board-ticket-002"}` (a parent with 4 children). It answers the worktree `C:\dev\_et\after-1-2-1\pixel\work\repo-002`.
3. Call `board.overview` with header `X-CDD-Project: C:\dev\_et\after-1-2-1\pixel\work\repo-002`, as that ticket's chat (and its chat bar) does.

## Expected

`Board.overview`: "It stays small however many tickets the board holds, because only the active ticket sends its progress." `kanban_tools_spec.py`: "should stay as small as a ticket with no text", `len(json.dumps(overview)) < 40_000`.

## Actual

- 52,919 characters in 2.90 s. From the repository's own chat (active is main) it is 39,678, already just under 40,000 with nothing open.
- The active ticket alone: `progress` 25,172 (17 fidelities, each with 7 full slash commands that repeat the session.json's absolute path, 119 copies of the path), `stage_work` 8,119, `parent_choices` 3,579 (every ticket on the board by name, 148 names), `session` 2,084, `prompts` 1,241, `new_chat_link` 1,204.
- `parent_choices` grows by a name for each ticket on the board, so the overview still grows with the board; and a project in a deeper folder grows `progress` by 119 characters for each extra character of path. The chat bar's TypeScript reads none of `parent_choices`, `stage_work`, or `prompts` (grep `harness/chat-ui/pane`).
- For scale: the #107 debug note shows Claude Code refusing 74,106 characters; this answer is about 70% of that.

## Tier that should catch it

Unit (`kanban_tools_spec.py`): its size examples use "a dozen tickets" and a short temp path, so `parent_choices` and the repeated path stay small. An example with 150 tickets and the active ticket a parent would fail its own 40,000 bound.

## Also seen by
