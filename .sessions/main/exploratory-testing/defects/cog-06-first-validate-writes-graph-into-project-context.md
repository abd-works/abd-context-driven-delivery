# cog-06 The session's first validate writes a graph.json into the project's own .context, which then shows among the ticket's files

**Title** - The first `validate.validate` in session checkout-flow wrote `work/repo/.context/graph.json` (untracked, 212 KB, practices stories, ddd and ux: the ones on then), beside the session's own `.sessions/checkout-flow/graph.json`.

**Charter** - theme 7. **Tester** - Cog.

**Story** - no scenario covers this. `harness/graph/graph.py` line 1428 promises: "A session's graph is written into the session's own folder (`.sessions/<session>/graph.json`), never the project's `.context`".

**Module and class** - where the validate's graph is built and saved: `harness/graph/graph_build.py` (a build "saves the graph it built in its folder's graph.json") reached from `cdd_guidance/actions/validate/validate.py` *Validate*. Not narrowed further.

**Severity** - cosmetic (a stray, untracked file in the person's project: `ticket.root_files` lists `.context/graph.json`, so the Files app shows it, and a person committing the whole worktree commits it). It also holds only the practices that were on at that moment, so a reader of it after a practice is switched on sees an old graph without it.

## Steps

Sandbox and server as in cog-01; `work/repo` clean after `git commit` of the Bookshop files.

1. `ticket.create {"title":"Checkout flow"}`
2. `generate.generate {"guidance":"ux-ia ddd-bounded-context session=.sessions/checkout-flow/session.json"}`
3. `validate.validate {"guidance":"ux-ia ddd-bounded-context session=.sessions/checkout-flow/session.json","paths":["ux/ux.json",".context/bounded-context-map.md"]}` (16:54:09 to 16:54:12 UTC)
4. `git status --short` and `ticket.root_files {"ticket":"checkout-flow"}`

## Expected

The graph saved only under `.sessions/checkout-flow/` (and the checked graphs under its `.context/checked-graphs/`); nothing new in the project's `.context`.

## Actual

`?? .context/graph.json`, modified 16:54:10 UTC, keys `version, overlays, practices` with practices `['stories', 'ddd', 'ux']`. `ticket.root_files` lists `.context/graph.json` with no fidelity. `.sessions/checkout-flow/graph.json` exists as well.

## Tier that should catch it

Heavy (a real validate in a session on a scratch repository, then a check that the project's `.context` holds no graph.json). `graph_json_spec.py` checks the folder save for a graph no session holds, not that a session's validate leaves the project alone.

## Triage (Tack)

**Confirmed. In `harness/graph`, which Patch owns; triaged, not fixed by Tack.** Severity: cosmetic, as reported (a stray untracked file in the project that the Files app lists and a whole-worktree commit picks up; it also goes stale as practices are switched).

Reproduced in process on a copy of Cog's sandbox repository (`C:\dev\_et\after-1-2-1\tack\work\cog\repo`, script `c6.py`): a validate made as a chat's call (`ToolRequest(answers_a_chat=True)`, so its graph is built in a worker process) on a session with no saved graph wrote `.context/graph.json` in the project and none in `.sessions/checkout-flow/`. The same validate made in process, not as a chat's call, wrote nothing into the project's `.context`.

**Cause:** `GraphReads.hold_whole` loads the whole working copy with `BuildTask(BuildStep.READ, saves=True, apart=True)`. In the worker, `GraphBuild.carry_out` sets the graph's scope, practices, patterns and overlays from the *BuildOrder*, but not `Graph.kept_in`, the session folder the graph is kept in. So `_finish` -> `Graph.save_json` -> `Graph.saved_file` falls back to the loaded folder's `.context/graph.json`. That breaks the promise in `save_json`'s docstring ("A session's graph is written into the session's own folder ... never the project's `.context`").

**Suggested fix for Patch:** have *BuildOrder* carry `kept_in` from the server's graph, and `GraphBuild.carry_out` set it on the worker's graph before it builds, so the worker saves where the server would. A heavy spec in `harness/graph/graph_worker_heavy_spec.py`: a graph kept in a session folder loads apart with `saves=True`, then the project's `.context/graph.json` does not exist and the session folder's does.

Nothing in `space/session`, `harness/guidance_actions` or `cdd_guidance/actions` needs to change: *CheckedGraph* only asks the session's graph to hold the whole working copy.

## Triage (Patch)

**Confirmed, cosmetic (as Tack triaged it).** Held first in `harness/graph/graph_worker_heavy_spec.py` ("a session's graph that a worker process saves"): a graph kept in `.sessions/checkout-flow` loaded for a chat's call, then made to hold the whole working copy apart (as a validate's checked graph does), wrote `.context/graph.json` in the project and nothing in the session folder; both examples failed before the fix.

**Flow B** (the worker build boundary is covered by `graph_worker_heavy_spec.py`, which runs the real worker): the heavy examples above, then a unit example in `harness/graph/project_patterns_spec.py` that a *BuildOrder* carries the folder the graph is kept in.

**Fix** - *BuildOrder* carries `kept_in` from the server's graph (`BuildOrderDocument.kept_in`), and `GraphBuild.carry_out` sets it on the worker's graph before it builds, so the worker's `save_json` writes into the session's own folder as the server's would. Docs: `harness/graph/.context/module-context.md`.

(This file was copied into Patch's worktree from main, where Tack triaged it; the lead's merge keeps one copy.)
