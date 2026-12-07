# pixel-05: Every board call scans every session folder once for each ticket, so on 150 tickets each overview, move, tag, or refusal takes 2.5 to 3.7 seconds and the time grows with the square of the board

**Charter:** theme 5, board answers for a big board. **Tester:** Pixel.

**Story:** Move Work Forward From Chat Bar (the bar reads `board.overview` every turn) and Move Work Forward On Session Board. No scenario sets a time; the charter's bar is "a few seconds".

**Module and class:** `space/session/session_checkout.py` `SessionCheckout.candidate_branches` (called from `_found_branch` for every ticket whose own branch does not exist yet) calls `space/session/sessions.py` `SessionListing.open_names()`, which lists `.sessions` and runs `is_open` (`is_dir`, `session.json` `is_file`, maybe `rglob`) on every folder. Once per ticket, over every folder: n x n file checks.

**Severity:** wrong result (slow). The chat bar's every-turn read takes about 3 s on this board, four chats at once take 4.8 s each, and a robot moving 100 tickets spends four minutes waiting.

## Steps

1. Sandbox server `python -m harness.mcp --port 8941` from the build, throwaway `CDD_HOME`; project `work/repo` with about 150 open tickets (100 created with `ticket.create`, 50 children with `ticket.add_child`), none activated, so none has a branch.
2. Time `board.overview`, `ticket.move_to`, `ticket.tag` through MCP.
3. Profile in process (from the build's folder, same environment):
   ```python
   s = ProjectToolsets.of_repo('.').for_project(Path(r"C:\dev\_et\after-1-2-1\pixel\work\repo"))
   cProfile: json.dumps(data_of(s.invoke("board.overview", {})))
   ```

## Expected

A board call answers within a few seconds however many tickets the board holds; reading one ticket's branch should not list every session again.

## Actual

| Call | Board size | Seconds |
|---|---|---:|
| `ticket.create` | 1 ticket | 0.12 |
| `ticket.create` | 100 tickets (average / slowest) | 1.34 / 2.86 |
| `board.overview` | ~150 tickets | 2.7 - 2.9 (in process 3.38) |
| 4 x `board.overview` at once | ~150 tickets | 4.8 each |
| `ticket.move_to` (average; a refused parent move also takes 3.1 s just to refuse) | ~150 | 2.5 |
| `ticket.close` | ~150 | 2.9 |
| `ticket.tag` / `ticket.activate` / `ticket.add_child` | ~150 | 3.7 / 3.7 / 3.6 |
| `board.show` | ~115 / ~150 tickets | 7.45 / 10.04 |

Profile of one overview (3.375 s): `open_names` called 154 times, all from `candidate_branches`, cumulative 2.72 s; `is_open` 23,147 calls; `nt.stat` 47,591 calls taking 2.4 s. So 80% of the overview is this one scan repeated per ticket. Twice the tickets means four times the checks.

## Tier that should catch it

Heavy: a `*_heavy_spec.py` timing `board.overview` on a board of 150 real session folders. Unit specs use a dozen tickets, where n x n is 144 checks and invisible.

## Also seen by

## Triage (Tack)

**Confirmed.** Severity: wrong result (slow), as reported: the time grows with the square of the board.

Reproduced at the unit tier, counting folder checks: a board's read of five sessions' branches in one answer made 30 open-session checks of the 5 session folders (one listing for `Sessions.all()` and one more for each ticket's `candidate_branches`). Cause as reported: `SessionCheckout.candidate_branches` calls `SessionListing.open_names()`, which listed `.sessions` and checked every folder each time.

**Fix** (`space/session/sessions.py`): *SessionListing* lists the open sessions' folders once for each answer (`HeldForAnswer`, the same holding the session's own reads use), and `work_folders` and `open_names` both read that one listing. A session moved or removed in the middle of an answer drops the listing (`HeldSessions.moved` / `removed` call `SessionListing.forget`). A session made writes its record, and that write begins a new answer.

**Measured** on a copy of Pixel's 147-folder board (`C:\dev\_et\after-1-2-1\tack\work\pixel\repo`, script `p5.py`, in process): `board.overview` answers in 0.42 to 0.52 s (Pixel measured 3.38 s in process). `is_open` runs 200 times per overview, down from Pixel's 23,147, and `open_names` still runs 153 times, now from one listing.

**Test** (Flow B: the board's and the sessions' heavy specs already run every boundary here; the speed is held by counting checks, not seconds): `space/session/session_spec.py`, "a session read for a board" / "that is one of several whose branches a board reads in one answer": "should check each session folder once for the whole answer" - seen failing first (`expected: 30 to equal 5`), passing after.
