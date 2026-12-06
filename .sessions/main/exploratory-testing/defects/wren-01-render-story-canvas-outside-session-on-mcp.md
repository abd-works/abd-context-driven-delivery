# wren-01: ux.render_story_canvas always fails on MCP with UxOutsideSession, even with the chat's session open

**Charter:** 8 (UX map in the graph's JSON format, canvas with no project script)
**Tester:** Wren
**Story:** no scenario covers this; theme 8's promise "`ux.render_story_canvas` renders any project's canvas through MCP on the session's graph" (`cdd_guidance/practices/ux/.context/module-context.md`, `story_canvas.md` *Steps* 4, `ux.md` step 10).
**Module and class:** `cdd_guidance/practices/ux/ux.py`, `Ux.render_story_canvas` (line 242). The MCP server serves its own `Ux` instance, which no session ever calls `work_in` on; `PracticeGuidance` has no `for_call` that answers the chat's session's own practice (`harness/agent_tools/agent_tools.py:701` returns `self`). So `self.session` is always `None` on the server.
**Severity:** blocks work. No project can render its canvas through the operation the guidance and the board-comment answer both name, so the "no project script" promise cannot be met.

## Steps

1. Build under test `16e09201d`. Start a cdd server from it: `cd build-under-test; CDD_HOME=C:\dev\_et\release-2\wren\cdd_home PYTHONUTF8=1 python -m harness.mcp --port 9081`.
2. A project `C:\dev\_et\release-2\wren\work\full` (a git repo; copy of `test-area/pml-web` with a `ux/ux.json` naming `theme`, `prototype_screen`, `production_views` and a screen `view`).
3. Through MCP with headers `X-CDD-Project: <project>`, `X-CDD-Chat: wren-chat-1`:
   - `sessions.switch {"name": "main"}` -> OK; `sessions.current {}` -> session `main`, ux root `ux`.
   - `ux.render_story_canvas {}`.
4. Also from a second chat id, and with `{"session": "main"}` (refused: unexpected keyword argument).

Driver: `C:\dev\_et\release-2\wren\tools\call.py <project> <tool> '<json>' [chat]`.

## Expected

The canvas renders into `ux/design-canvas/version-1/` (or stops with `FixturesNotBuilt` naming the missing pattern overlay), as `Ux.render_story_canvas`'s docstring and `story_canvas.md` step 4 promise.

## Actual

```
ISERROR
UxOutsideSession: Ux works in no session, so it knows no project roots to render the story canvas from.
```
Every time, from every chat, with the session open. `.sessions/main/session.err` holds the trace ending at `ux.py`, line 243.

## Tier that should catch it

Heavy (or e2e): a spec that calls `ux.render_story_canvas` through a real cdd server (`SpecServer` / `SpecChat`) on a project with an open session. `ux_spec.py` only calls `render_story_canvas` on a `Ux` it gave a session by hand (`work_in`), and its MCP examples check only that the tool is in the catalogue and is a long call, so the server path was never run.
