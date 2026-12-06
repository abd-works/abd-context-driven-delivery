# pixel-04: `backlog-item.start` on a parent item answers 110,974 characters, so the chat bar's own Start from the Backlog gets an answer past MCP's limit

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward From Chat Bar / Show Backlog Items In Session List (start an item from the session list); Organize Ticket Hierarchy (a parent starts with its children).

**Module and class:** `space/kanban/backlog_item.py` `BacklogItem.start` (and `start_under`, which answers `reassign_parent`'s whole ticket) returns the started `Ticket` whole, each child whole, rather than `in_answer()`. Called by `harness/chat-ui/pane/hooks/chat-bar/session-client.ts` line 62.

**Severity:** blocks work. The chat bar's Start on a parent item waits for an answer Claude Code refuses (the #107 note shows 74,106 characters refused), so the bar reports the start as failed although the tickets were opened, committed and pushed.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941`, throwaway `CDD_HOME`, header `X-CDD-Project: <work/repo>`; board of about 150 tickets.
2. `backlog-item.create {"title": "Backlog idea 01", "text": <2,000 characters>}`, then two more items and `backlog-item.nest_under` each under "Backlog idea 01".
3. `backlog-item.start {"backlog_item": "Backlog idea 01"}`, as the chat bar's session list does.

## Expected

The same answer shape af30e8874 gave moves, close, archive and activate: the ticket as the overview sends it, children by name, "so a plan-sized ticket stays under MCP's answer size limit"; under the 40,000 characters the spec holds the overview to.

## Actual

110,974 characters in 3.08 s: the parent `backlog-idea-01` with its 2,000-character text and its two children sent whole, 37,434 characters each. The work did happen (tickets opened in Discovery), only the answer is too large for the caller to read. A parent with more children grows by about 37,000 characters each.

## Tier that should catch it

Unit (`kanban_tools_spec.py`) for the answer shape; the chat bar's `backlog-in-session-list.test.ts` fakes the answer, so it never sees the real size. A spec per published tool that returns a ticket, on a parent with children, would catch this and pixel-02 together.

## Also seen by

## Triage (Mender)

**Confirmed**, severity **blocks work**. `BacklogItem.start` returned the started ticket whole, each child whole; the unit fixture in `space/kanban/kanban_tools_spec.py` (a Backlog parent holding a 76,800-character plan, two children) measured 166,654 characters. `start_under` already answered trimmed after pixel-02, since it answers `reassign_parent`'s ticket.

**Flow B** (known area: the server tier and `kanban_tools_git_heavy_spec.py` start items through the MCP server; the chat bar's `session-client.ts` reads only the answer's `name`). Failing first: `backlog-item.start` and `backlog-item.start_under` added to "a card tool's answer" (`CARD_TOOL_CALLS`), whose published-tool check now covers them too.

**Fix** - `BacklogItem.start` answers `ticket.in_answer()`. Its own callers (a parent starting its children, `start_under`) act on the answered ticket, which is the same session's ticket. In the sandbox (cdd server 8991), starting a Backlog parent with two children answers 30,469 characters, `text` empty and children `[{"name": "backlog-idea-02"}, {"name": "backlog-idea-03"}]`. The rest of that size is the ticket's own progress and stage work, which pixel-03 trims.
