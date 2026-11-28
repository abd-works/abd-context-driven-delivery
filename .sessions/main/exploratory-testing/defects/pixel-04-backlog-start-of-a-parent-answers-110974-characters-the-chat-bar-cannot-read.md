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
