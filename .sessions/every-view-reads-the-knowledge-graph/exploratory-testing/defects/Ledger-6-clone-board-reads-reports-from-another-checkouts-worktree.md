# Ledger-6: a clone's board takes each ticket's recorded worktree on trust, so its report links and violations come from another repository's checkout

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Work Fidelity Outputs On Board (stage report links, 68fe3a995; Complete summaries); no scenario covers a session.json whose `worktree` is not a worktree of this repository.
- **Module and class:** `space/kanban` ticket checkout / progress reads (`Ticket.checkout`, `FidelityProgress.report_file`, `StageWork.reported`) take `session.json`'s `"worktree"` as the ticket's checkout without asking git whether this repository has that worktree.
- **Severity:** wrong result (and a hazard: tools acting on those tickets would act on another repository's checkout)

## Steps

1. `git clone --local C:\dev\abd-cdd-every-view-reads-the-kno <sandbox>\project` and check out 834b670f4, as charters.md says. The committed `.sessions/*/session.json` files carry `"worktree": "C:\dev\abd-cdd-every-view-reads-the-kno"`, `"C:\dev\abd-cdd-comment-on-violations-an"`, `"C:\dev\abd-cdd-sync-design-canvas-with"` and three more.
2. `git -C <sandbox>\project worktree list` names only `<sandbox>\project`.
3. Own server on 48105, own CDD_HOME: `board.show {}` for the clone.
4. List every `report_file` in the answer and test it against the clone.

## Expected

A recorded worktree that is not one of this repository's worktrees is not this ticket's checkout: the board reads the ticket's reports from the clone's own `.sessions/<ticket>/` (or says the worktree is gone), so the clone's board describes the clone.

## Actual

`board.show` answers report links that point into other repositories:

```
C:/dev/abd-cdd-every-view-reads-the-kno/.sessions/every-view-reads-the-knowledge-graph/validation-reports/stories-hardening-20261204T162258.md
C:/dev/abd-cdd-every-view-reads-the-kno/.sessions/every-view-reads-the-knowledge-graph/validation-reports/clean-engineering-code-20261204T090727.md
C:/dev/abd-cdd-comment-on-violations-an/.sessions/comment-on-violations-and-tickets-from-the-board/validation-reports/bdd-behavior-20261201T175318.md
...
```

The answer names six foreign checkouts (`abd-cdd-cached-knowledge-graph-t`, `abd-cdd-comment-on-violations-an`, `abd-cdd-every-view-reads-the-kno`, `abd-cdd-release-`, `abd-cdd-sync-design-canvas-with`, `abd-cdd-toggle-ui-only`). The clone's board shows the person's live ticket progress and violation counts from their real checkout as the clone's own. The same happens to any repository moved or copied with its `.sessions/` (a second clone, a new machine, a renamed folder). I stopped calling tools on those tickets, since a close, move or validate would work on the other checkout.

## Tier that should catch it

Unit (kanban, with *MockGit*): no example has a session whose recorded worktree is not in `git worktree list`. Heavy would show it with a real `git clone`.

## Triage (Sparky, card e50b34df6abc)

**Status:** confirmed. **Severity:** wrong result, and a hazard: a close, move or validate on such a ticket would act on another repository's checkout.

**Cause:** `SessionCheckout.own_worktree` (space/session/session_checkout.py) took the folder `session.json` records as the session's worktree whenever that folder existed on disk. It never asked git whether this repository has that worktree. The session's work folder, and with it the reports folder, the board's report links and the violation counts, then pointed into the other checkout.

Reproduced at unit tier with *MockGit*: a session whose record names an existing folder that git does not list took that folder as its checkout root and work folder.

**Fix:** a recorded worktree is the session's only while git lists it among this repository's worktrees (`CheckoutWorktrees.has`). Otherwise the session finds its worktree by its branch, as before, or has none, and its work stays in its record folder.

**Tests:**
- Unit, `space/session/session_spec.py`, "whose record names a worktree that is another repository's checkout". It was red before the fix: the checkout root and work folder were the foreign folder.
- `space/session/files/session_files_spec.py` had made its worktree by recording a folder alone. It now registers the worktree with *MockGit*, as a real ticket's worktree is.
