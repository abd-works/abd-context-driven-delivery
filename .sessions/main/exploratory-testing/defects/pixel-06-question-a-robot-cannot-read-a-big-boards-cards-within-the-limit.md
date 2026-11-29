# pixel-06 (question): A robot cannot read a big board's cards inside MCP's limit: the overview names open top-level tickets only, and the only fuller call, `board.show`, is 6 MB

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward On Session Board / See Work On Session Board. No scenario covers a robot reading the board through MCP.

**Module and class:** `space/kanban/board.py` `ColumnOverview.tickets` (names only, open top-level cards, nothing for Complete), `BacklogItemOverview` (titles only); `Board.show` (every card whole).

**Severity:** question. The overview is shaped for the chat bar, by design; the question is which call a robot (or the supervisor's queue robots) should use to see a big board, since today there is none within the limit.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941`, throwaway `CDD_HOME`; project `work/repo` with 100 tickets over every stage (In progress and Done), 25 with 1-3 children moved to other stages, 10 closed, 20 backlog items (5 with children), every idea 2,000 characters.
2. `board.overview` (39,591 characters, 2.8 s).
3. `board.show` (5,988,852 characters, 10.04 s).

## What the overview leaves out, and where else it can be read

| A robot needs | In `board.overview` | Other call within the limit |
|---|---|---|
| Whether a ticket is In progress or Done in its stage | no: one `tickets` list per stage | none (`board.show` only) |
| Child tickets stacked in a parent (`child-1-of-ticket-003`) | no | none |
| Closed tickets in Complete (`big-board-ticket-095`) | no: Complete sends `tickets: []` | none |
| A ticket's title, tags, or idea text | no (name only) | none (pixel-01: no `ticket.show`) |
| A backlog item's idea text | no (title only, by design) | none: no `backlog-item.show`; `backlog-item.edit_text` would overwrite it |

`board.show` holds all of it, but at 6 MB it is about 80 times what Claude Code accepts (74,106 characters were refused in #107), and it takes 10 seconds.

## Question for the supervisor

Is a robot meant to read the board only through the overview plus a per-card call (then `ticket.show` / `backlog-item.show`, or a column call, are missing), or is `board.show` meant to be reachable by MCP at all on a big board? Today a robot asked to "read a hundred tickets" can name them but not see their place, children, or text.

## Tier that should catch it

Unit (`kanban_tools_spec.py`) once the intended call is decided; a heavy spec measuring `board.show` on 150 tickets would show it is not an MCP answer.

## Also seen by

## Triage (Mender)

**Confirmed as described; a question for the supervisor and the person**, severity **question**. Nothing changed for it.

**Recommendation** - a robot reads the board through `board.overview` plus files, and `board.show` stays the board page's read, not an MCP answer on a big board:
- `board.show` sends every card whole for the page, which reads it over HTTP from the board's own server; on a big board it can never fit an MCP answer, and trimming it would take from the page what it draws.
- `board.overview` is the robot's map, and it should say where each card is, still by name: each stage's tickets split into `in_progress` and `done`, a parent's children by name under it, and Complete's tickets by name (perhaps the latest few, since Complete only grows). Those are names, so the overview stays small; it is a change to `ColumnOverview` in `space/kanban/board.py`, Mender's, once agreed, with the chat bar's TypeScript reading the new lists or ignoring them.
- A card's text is its idea file, which every card answer now names (pixel-01: `<name>.md` beside `session.session_file` under `session.root`; a backlog item's `path`). A robot with file access reads it there; no `ticket.show` or `backlog-item.show` is needed, and a plan-sized text could not come back inside the limit anyway.
- If MCP-only robots (no file access) become real, add one paged read of a card's idea file, not a whole-card read.
