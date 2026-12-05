# Ripple-3: The after-edit check of one story map edit takes 80-90 s on a partial graph and about 14 minutes once the session's graph holds the whole working copy

- **Title:** `session.check_changed_artifact` on `.context/story-map.md` after a one-word edit takes 82-90 s before any whole read, and about 14.5 minutes (refresh 7.5 min + validate 7 min) once the graph holds the whole working copy; every other edit's check is put off for that whole time, so the chat bar's count lags an agent's edits by many minutes.
- **Charter:** 3, the graph under file changes (card ca5ccd5d07ad). **Tester:** Ripple.
- **Story:** connect-sessions-across-channels-and-apps / check-work-in-generate / Check Graph Rules When An Artifact Changes, "An edited story map's broken rule is counted on the chat bar" (the count moves only many minutes later). Theme 3 behaviour: "the session's graph refreshes after each edit".
- **Module and class:** `space/session/validation/changed_artifact.py` `ChangedArtifact.check_now` / `_read_as_edited` -> `harness/graph/graph_reads.py` `GraphReads.refreshed(joins=True)` -> `_carry_out_joined` -> `_refresh` -> `harness/graph/graph_build.py` REFRESH (in the worker, apart); then `Validate(edited_only=True)`.
- **Severity:** blocks work (an agent editing fast never sees its count follow its edits; checks pile up behind one).

## Steps
1. Sandbox clone of 834b670f4 (this repository, story map of 3,016 lines, 758 stories); own server on 48103; `sessions.switch {"name":"ripple-graph","create":true}`.
2. Change one word of a story heading in `.context/story-map.md`; call `session.check_changed_artifact {"session":"ripple-graph","path":".context/story-map.md"}`. Time it.
3. Change one more word; check again. Time it.
4. Make the graph whole (here `session.file {"path":".context/story-map.md","rules":true}`, see Ripple-2; any whole read does it).
5. Change one more word; check again (it is put off while anything else holds the graph; read session.log's validate line and the validation report's timestamp).

## Expected
`ChangedArtifact.check` docstring: "the session's graph refreshes just the file, never reading the whole working copy first, so the check after each edit stays quick however large the session's roots are."

## Actual
- Step 2: `-> 81.85s`, checked `["stories-story-map"]`.
- Step 3: `-> 90.28s`.
- A `graph.refresh {"paths":[".context/story-map.md"]}` alone takes 25-60 s per run (answers "still running after 10 seconds").
- Step 5 (put-off check, the graph whole, 161 MB graph.json): graph freed at 17:39:29 (session.log "graph rebuilt the whole graph"); validation report `stories-story-map-20261204T174700` started 17:47:00; session.log `validate Stories story_map ...` at 17:53:57. Graph worker held one core the whole time (CPU 1,000 s -> 1,880 s).
- During all of it, other calls answered in under a second, and other checks were put off at once (good), but each waited for this one.

## Tier that should catch it
Heavy: `graph_incremental_heavy_spec` refreshes a slice, not the whole repository; no spec times an after-edit check of a large story map on a whole graph. Unit tier fakes the build.

## Second measurement on the whole graph
Another one-word edit, its check put off at 17:55:5x behind the previous one: report `stories-story-map-20261204T180251` started 18:02:51 (refresh about 7 minutes), validate line logged 18:09:35, about 13.7 minutes in all. Same shape both times: about 7 minutes refreshing one file, about 7 minutes validating it.

For contrast, on a five-file project (`C:\dev\_hardening\every-view\graph-refresh\small`) the same check answers in 0.3-0.5 s, and twelve checks fired at once while editing answer in 1-3 s with the graph correct afterwards, so the cost grows with the size of the graph, not with the file checked.
