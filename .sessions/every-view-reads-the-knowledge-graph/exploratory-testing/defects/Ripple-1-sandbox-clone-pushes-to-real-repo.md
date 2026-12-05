# Ripple-1: A sandbox clone made as the charters say pushes its session saves to the real repository

- **Title:** `sessions.switch create` in a `git clone --local` sandbox commits the session, merges origin, and runs `git push -u origin <branch>` against the real checkout `C:\dev\abd-cdd-every-view-reads-the-kno`.
- **Charter:** 3, the graph under file changes (card ca5ccd5d07ad). **Tester:** Ripple.
- **Story:** no scenario covers this; it is the shared sandbox setup of `charters.md` meeting `SessionSaves` (`space/session/session_saves.py`).
- **Module and class:** `space/session/session_saves.py`, `SessionSaves._save_queued` / `_save`.
- **Severity:** question (test-environment hazard for every tester; the product does what it is built to do).

## Steps
1. `git clone --local C:\dev\abd-cdd-every-view-reads-the-kno <sandbox>\project` (origin is now the real checkout), then `git reset --hard 834b670f4` (the clone stays on branch `every-view-reads-the-knowledge-graph`, the origin's HEAD and so the clone's default branch).
2. Start your own server on your port with your CDD_HOME; call `sessions.switch {"name":"ripple-graph","create":true}` with `X-CDD-Project` = the clone.
3. Read the server's output.

## Expected
Charters.md: "That clone is yours to commit in; the real repository is not" and "Out of bounds for all: ... pushing anything".

## Actual
The clone got commit `40976088a sessions: ripple-graph name ripple-graph`, then `Merge remote-tracking branch 'origin/every-view-reads-the-knowledge-graph'` (it pulled the real repo's newer commit a3ff0a158), then the server logged:

```
the board's saves on main failed: Cannot connect git: git push -u origin every-view-reads-the-knowledge-graph failed in C:\dev\_hardening\every-view\graph-refresh\project: remote: error: refusing to update checked out branch ...
 ! [remote rejected] every-view-reads-the-knowledge-graph -> every-view-reads-the-knowledge-graph (branch is currently checked out)
```

It was refused only because that branch is checked out in the real checkout. A tester whose clone's default branch is not the one checked out there (or after the person switches branch) would push into the real repository. Every later session save retries the push.

## Workaround used
`git init --bare <sandbox>\origin.git` and `git -C <sandbox>\project remote set-url origin <sandbox>\origin.git` right after cloning. Suggest the supervisor tell every tester to do the same, and add it to charters.md's shared section.

## Tier that should catch it
None: it is the test setup. A heavy spec of SessionSaves already pushes to a local bare origin; nothing checks the charters' clone recipe.
