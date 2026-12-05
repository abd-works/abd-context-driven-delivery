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

## Triage (Gauge, card 4879c4ec5400)

- **Status:** confirmed, in two parts; the first is fixed. **Severity:** blocks work.
- **Reproduced** on generated projects (a story map of S stories and S/2 one-class code files, Stories and Clean Engineering): a one-word story map edit's refresh took 0.18 s at 100 stories / 50 files, 0.84 s at 400 / 200 and 3.1 s at 400 / 400, so it grows with the graph, not the file. And the after-edit check ran that refresh twice: once in `ChangedArtifact._read_as_edited`, then again in the story map fidelity's `Validate(edited_only=True)` (`CheckedGraph._built_at`), for the same unchanged file. That is the "7 minutes refreshing, 7 minutes validating" the report measured.
- **Fix (part 1):** a refresh of exactly the files the graph's last refresh read, each still as it was (content hash), with no change counted in the graph since (`GraphBuild.revision`), builds nothing and only writes the checked nodes (`RefreshedFiles` in `harness/graph/graph_reads.py`). The check now runs one build: on the generated project the validate's refresh fell from 0.74 s to 0.16 s (writing the checked nodes).
- **Left (part 2), not fixed:** each refresh still costs in proportion to the whole graph. Profiled at 400 stories / 400 files, a story map refresh spends 1.3 s of 3.1 s in Clean Engineering's `read_working_copy` link passes (`ClassLinks`, `CallLinks`, `StatementLinks`, `FieldLinks`, `ComparedFacts`) over every class, though no code file changed, 1.1 s in rule checks (`unused_operations` over every operation) and 0.2 s rebuilding every practice's tree. Making that proportional means a refresh leaving a practice alone when it reads none of the refreshed files, lost no edge to them and reads after no practice that did; that touches every practice's reading (Dash's Stories, Clean Engineering), so it is for the lead to assign.
- **Tests that hold it:** unit, `space/session/validation/changed_artifact_spec.py` "that checks one edited file ... should read the edited file into the graph once" (red at `['refresh', 'refresh']`); `harness/graph/graph_reads_spec.py` "a graph's refresh of a file its last refresh read" (same file: one build; changed file or another refresh between: built again).
- **Heavy spec to add:** an after-edit check of a one-word story map edit on the whole repository's graph, timed, in `graph_incremental_heavy_spec` or a new `changed_artifact_heavy_spec`.

## Triage, part 2 (Gauge, card bb30815d0a97)

- **Status:** part 2 fixed for reading and trees; rule checks over a whole practice still run on every refresh, by design.
- **Fix:** a refresh reads again only the practices it must (`GraphBuild._read_again`, `harness/graph/graph_build.py`): a practice that dropped a node or a non-link edge to the refreshed files (`_forget` now answers them), a practice whose reading may read one of the files (`PracticeReading.may_read`, true by default; Clean Engineering answers for code files, its drawings, model documents and module cards, BDD for spec files and the context config), and a practice that reads after one already read. Links across practices, source order and rules still cover every practice. Only the practices the change reached rebuild their explorer tree (`RuleReach.changes`, `GraphPractices.rebuild_trees(changed)`). DDD keeps the default, so it is read on every refresh.
- **Timings, one-word story map edit's refresh:** 100 stories / 50 files 0.18 s -> 0.12 s; 400 / 200 0.84 s -> 0.45 s; 400 / 400 3.08 s -> 0.71 s.
- **Checked against a fresh build** (five practices, edits to the story map, a code file, and a removed story): graph state identical. The Clean Engineering explorer tree after a code file edit differs from a fresh build's in 2 places, the same 2 with the old behaviour forced, so that ordering difference was there before this change.
- **Still in proportion to the graph:** whole-practice rule checks that declare no facts they read (`reads_facts` None, such as `unused_operations`, which reads other practices through CodeReach); RuleReach's record of every node; DocumentLinks and source order over every practice.
- **Test that holds it:** unit, `harness/graph/refreshed_practices_spec.py` "a refresh of a story map alone ... should read Clean Engineering no time" (red at 1 before the fix).
- **Heavy to run at the end:** `graph_incremental_heavy_spec`, and a timed after-edit check of a one-word story map edit on the whole repository's graph.
