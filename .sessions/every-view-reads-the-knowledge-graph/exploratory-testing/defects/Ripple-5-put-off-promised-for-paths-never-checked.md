# Ripple-5: While the graph is busy, the after-edit check promises a later check for paths it will never check, and an empty path then fails silently into session.err

- **Title:** `session.check_changed_artifact` answers `put_off: "...the file is checked once that change ends"` for a path outside the session's roots, a missing path, and an empty path, none of which is ever checked; the empty one later fails in the put-off thread with `EmptyPathNamedError`, logged as an `error` line no caller sees.
- **Charter:** 3, the graph under file changes (card ca5ccd5d07ad). **Tester:** Ripple.
- **Story:** check-work-in-generate / Check Graph Rules When An Artifact Changes; no scenario covers a put-off check of a path outside the roots.
- **Module and class:** `space/session/validation/changed_artifact.py`, `ChangedArtifact.check` (takes the graph or puts off before any path is looked at) and `PutOffChecks._check`.
- **Severity:** misleading message.

## Steps
1. While any call changes the session's graph (e.g. a check of `.context/story-map.md` on the large sandbox, Ripple-3), call `session.check_changed_artifact` with `{"session":"ripple-graph","path":"C:/Windows/win.ini"}`, then `"../notes.md"`, `"no/such/file.md"`, `""`.
2. Wait for the graph to be free; read `.sessions/ripple-graph/session.log` and `session.err`.

## Expected
Docstring: "Returns ... none for a file no such fidelity declares, or one outside the session's roots." With the graph free the same calls answer `checked: []` (outside / missing) at once, and an empty path is refused. A busy graph should not change that answer, since none of these needs the graph.

## Actual
Each answers in 0.15-0.3 s with `"checked": [], "put_off": "the session's graph is being changed by another call; the file is checked once that change ends"`. Later, session.log gets `2026-12-04T17:53:57Z error session.check_changed_artifact ... session.err` and session.err holds `EmptyPathNamedError: an empty path names no file or folder (named '')` raised in `PutOffChecks._check`. The outside and missing paths are dropped with nothing said.

## Tier that should catch it
Unit: a `changed_artifact` spec with the graph held by another call and a path outside the roots / empty path.

## Triage (Gauge, card 7b5dc712c94f)

- **Status:** confirmed. **Severity:** misleading message (and a silent failure into session.err).
- **Reproduced** on the seeded checkout-flow project with another call holding the graph's changing lock (`GraphChanging` in the spec): `../notes.md` answered the put-off message, `""` answered it too and failed later in the put-off thread.
- **Cause:** `ChangedArtifact.check` took or put off the graph before it looked at the path.
- **Fix:** `check` first works out the path (`_in_roots`): an empty path is refused at once with `EmptyPathNamedError`, as with the graph free; a path outside the roots is answered at once, checked by none, put off for nothing. A path under the roots that is not there is still put off, since after Ripple-4 the graph must drop what it read from it, and the message now says so ("the path is not there, so the graph drops what it read from it once that change ends") instead of promising a check.
- **Test that holds it:** unit, `space/session/validation/changed_artifact_spec.py` "that arrives while another call is changing the session's graph, naming a path no check needs the graph for". No heavy spec is needed: nothing here grows with the graph.
