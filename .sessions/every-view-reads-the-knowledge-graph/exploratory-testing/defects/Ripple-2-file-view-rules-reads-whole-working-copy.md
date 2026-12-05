# Ripple-2: session.file with rules reads the whole working copy, taking 12 minutes, and its first answer is an empty text

- **Title:** `session.file(path, rules=true)` on a session with no saved graph rebuilds the whole graph (12 minutes on this repository), though it promises the file's own rules "under a second"; the first call answers after 600 s with no text at all and no error.
- **Charter:** 3, the graph under file changes (card ca5ccd5d07ad). **Tester:** Ripple.
- **Story:** review-generated-work-in-file-viewer (the file view reading a file's broken rules); no scenario times it. Also breaks the theme 3 promise that the after-edit check is not held up: every check put off during that read waits the whole 12 minutes.
- **Module and class:** `space/session/files/session_file.py`, `SessionFile.reaches` calls `self._session.session_graph.current()`, which reads the whole working copy, for any read with rules or folds; `Session.file` docstring in `space/session/session.py` says "With rules, the rules it breaks read on its own, under a second".
- **Severity:** wrong result / blocks work (the viewer shows nothing for 10 minutes, then an empty file; after-edit checks are put off for the whole read).

## Steps
1. Sandbox clone of 834b670f4 (the full repository) with its own server: `python -m harness.mcp --port 48103`, own CDD_HOME.
2. `sessions.switch {"name":"ripple-graph","create":true}` (X-CDD-Project = the clone). No graph.json in `.sessions/ripple-graph/`.
3. `session.check_changed_artifact {"session":"ripple-graph","path":".context/story-map.md"}` once (82 s; leaves only edited-graph.json).
4. `session.file {"session":"ripple-graph","path":".context/story-map.md","rules":true}`.
5. Call it again with the same arguments.

## Expected
`session.file` docstring: "With rules, the rules it breaks read on its own, under a second; with cross_file, the rules only the whole working copy finds ... which takes far longer." RuleReads: "with rules, the rules the file breaks read on its own". So `rules` alone should not read the whole working copy.

## Actual
- Step 4: `-> 600.19s error=False` with an empty text content (no file text, no "still running" message).
- Step 5: answered after a further 137.6 s with the file; session.log: `2026-12-04T17:39:29Z graph rebuilt the whole graph: no graph is saved yet`; `graph.json` of 161 MB written. The graph worker used over 830 CPU seconds.
- A third identical call, the graph now whole: 5.7 s (still not under a second).
- While it ran, `session.check_changed_artifact` from another chat answered `put_off` (fine), but the put-off check could only run after the 12-minute read.

## Tier that should catch it
Heavy: a spec timing `session.file(rules=True)` on a session with no saved graph over a large checkout. The unit tier fakes the graph, so `current()` costs nothing there; the e2e Files app specs run on a small project.

## Triage (Gauge, card ea30747ac67b)

- **Status:** confirmed. **Severity:** blocks work (a viewer opening a file with rules waits for a whole working-copy read when no graph is saved).
- **Reproduced** in the unit tier: `session.file(path, rules=True, folds=True).reaches` on a session with no saved graph called `session_graph.current()`, which reads the whole working copy, though `rules` alone promises the rules the file breaks read on its own.
- **Cause:** `SessionFile.reaches` made the session graph current for every call, `cross_file` or not.
- **Fix:** with rules and no `cross_file`, `reaches` reads the lines each node reaches from the file's own read (`DocumentGraph.reached_in`, the graph a viewer reads one file into, reloaded only when the file's modification time changed); only `cross_file` makes the session graph current.
- **Test that holds it:** unit, `space/session/session_graph_spec.py` "asked, as the viewer asks, for the rules a code file breaks read on its own" (the reached lines are given, and `current()` is called 0 times).
- **Heavy spec to add:** one timing `session.file(rules=True)` on a large checkout with no saved graph, under a few seconds.
