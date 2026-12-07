# Widget - theme 3: starting work from the Backlog and the board at once

**Set-up:** a sandbox cdd server from the build (`python -m harness.mcp --port 8931`, `CDD_HOME=C:\dev\_et\after-1-2-1\widget\cdd_home`), called over MCP HTTP with `X-CDD-Project` set to `work\repo` (bare `origin.git` beside it). The board page was built from a `git archive` copy of the build in `widget\build` (npm install and build there, `.claude/language-adapters` copied in) and served on 8932, driven by Playwright with `chats.open` and `chat/*/send` blocked so no real chat was opened. Notes: `C:\dev\_et\after-1-2-1\widget\notes.md`.

## Worst defects

1. **widget-02** - Starting a parent whose child cannot start answers a failure, but the parent and the children before it are already opened, committed and pushed, and the failed child's idea file is left orphaned in `_backlog/<parent>/`, where no board read or tool can reach it. It needs no bad data: a chat starting one child while a person starts the parent is enough, and so is a duplicate title (`create` accepts the name of a nested child).
2. **widget-06** - A parent with open children closes through `ticket.close`, or through a drop above a closed card, though every other move refuses a parent. Its children are then drawn twice: as cards in Discovery and inside the closed card in Complete.
3. **widget-03** - `ticket.move_before` with a stacked child on either side moves the ticket into the other's stage, commits that move, and then answers `CardNotInColumnError`.
4. **widget-05** - `start_under` accepts a closed ticket as the parent, and the new child is then drawn twice.
5. **widget-07** - The stage lists on the page accept a parent's card and a child's row as drops. The parent gets a raw refusal, and the child's row only pulls the child out, leaving it in its old stage.
6. Questions: **widget-01**, a new ticket takes over an existing branch of its name together with that branch's foreign commits; **widget-04**, main accepts child tickets and then follows its child across stages.

## What held up

- Two or three callers starting the same item at once: one wins, and the others get `BacklogItemNotFoundError`. Nothing was started twice.
- Dropping a stale item that a chat had just started: the page shows the refusal clearly.
- A parent moved to the Backlog while a child was open in its worktree, then started again: everything comes back, and the worktree is reused.
- `move_to` Complete, `move_to` a lowercase "backlog", and moving main to the Backlog are all refused cleanly, and so are a parent's `move_to` and its cross-column `move_before`.

## Confusing

- Main is listed in `parent_choices`, and two levels of nesting are allowed, while the Backlog nests one level.
- Starting an idea under a ticket in Implementation drags that ticket back to Discovery, because a parent shows in the stage of its child furthest back. This follows the stated rule, but a person dropping a card will not expect it.
- WIP limits are advisory: starting a parent with three children puts Discovery at 4/3 without a word.
- The sandbox board's chat picker lists real chats on this machine (it reads chats through the shared harness). A Start from the board would open a real chat. Not tested on purpose; worth a look.

## Not reached

- The chat bar's own Backlog list in a live chat (out of scope). The person should walk Start from the session list in a real chat.
- The board's Start dialog through to activation and its chat (blocked on purpose).
- `ticket.reassign_parent` and Alt-drag orphaning, beyond a glance.

## Where the risk is

`BacklogItem.start` and `TicketMoves.move_beside` make several changes, each saved and pushed on its own, with no check up front and no undo. Any refusal partway through, whether a name clash, a race, or a stacked card, leaves the board half-changed. The rule that a parent moves only with its children is enforced move by move, not on `close`, so look for other paths that miss it the same way.
