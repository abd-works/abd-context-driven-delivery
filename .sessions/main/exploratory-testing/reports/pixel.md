# Pixel - theme 5, board answers for a big board

Sandbox `C:\dev\_et\after-1-2-1\pixel`: the build's cdd server on port 8941 with a throwaway `CDD_HOME`, and a real git repository `work/repo` with a bare `origin.git`. The board was built through MCP calls, as a chat makes them: 100 tickets, 50 children, 30 backlog items, ideas of 2,000 characters, spread over every stage and Complete. The notes are in `C:\dev\_et\after-1-2-1\pixel\notes.md` and every call's time and size is in `build-log.jsonl`.

## Worst defects

1. **pixel-02, pixel-04, pixel-07: answers still go past MCP's limit.** The size fix covers only `move_*`, `close`, `archive` and `activate`. Every other tool that returns a ticket still sends it whole, each child whole as well.
   - `ticket.tag` or `ticket.edit_text` on a parent: 143,039 characters.
   - `backlog-item.start` on a parent item, which the chat bar calls: 110,974 characters.
   - `edit_text` with a long plan: 113,625 characters.
   - `move_to` into the Backlog: 78,697 characters, with the text sent whole.
2. **pixel-01: the docstrings promise a `ticket.show` that does not exist.** No call returns a ticket's idea text within the limit. The only call that does send it is `board.show`, which is 6 MB and takes 10 s on this board.
3. **pixel-05: every board call scans every session folder once per ticket.** The time grows with the square of the board. On 150 tickets the overview takes 2.9 s, moves 2.5 s, and tag or activate 3.7 s; four chats reading at once wait 4.8 s each. The scan runs from `candidate_branches` to `open_names` and makes 80% of the overview's time.
4. **pixel-03: the overview passes its own 40,000 limit when read from a ticket's chat.** It is 52,919 characters there, and it still grows by a name for every ticket on the board (`parent_choices`).

## Questions

- **pixel-06:** Which call should a robot use to read a big board? The overview has no In progress or Done, no stacked children, no closed tickets, and no titles or text, and `board.show` is not an MCP answer at this size.
- **The overview's `active` field:** its docstring says it is none while main is active, but the overview sends main whole, at 29,000 characters. This is noted only, with no file.

## Confusing

- What the limit actually is. Claude Code counts tokens, not characters. I measured characters and compared them with two figures: 74,106 characters, refused in #107, and the 40,000 the spec allows the overview.
- `move_to` refuses a parent ("moves only with its children"), so a robot spreads parents over the stages by moving their children.

## Not reached

- `ticket.close` and `archive` on a parent with a long plan.
- `move_before` across columns on a big board.
- The board app reading `board.show` over HTTP (it is not limited by MCP, but at 6 MB and 10 s it is probably slow in the browser).
- Real token counts.
- Boards larger than about 150 tickets.

## Where the risk still is

- Any new tool that returns `Ticket` or `BacklogItem` will send the card whole unless someone remembers `in_answer()`. A single answer-shape rule tested over every published card tool would close this whole class of defect.
- Board read time grows with the square of the number of sessions. Closed sessions are listed too, so a repository with a long history slows down even with few open tickets. I did not measure this.
