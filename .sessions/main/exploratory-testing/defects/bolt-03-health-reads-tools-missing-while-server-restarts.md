# bolt-03: while the cdd server restarts, the chat bar says "Tools missing" and tells the person to reinstall

**Title** - During a `cdd.restart`, which waits for running calls (the chat bar's own 25-second guidance long-poll among them), `server-health.report` answers after 10 seconds with the server's "still running" sentence, not an error; the chat bar reads any answer that is not JSON as missing tools, so the health mark turns amber `!` with the headline "Tools missing - 290 loaded, server-health.report is not one of them." and the fix "Press Run install, then open a new session.", while `/ping` and `cdd.ping` both answer OK the whole time.

**Charter** - Bolt, theme 2 (chat bar reconnect, server health, ping and restart). **Tester** - Bolt.

**Story** - Move Work Forward From Chat Bar / Check CDD Server Health In Chat Bar / Display Server Health Mark, scenario "Show the tools missing mark" (only when server-health.report "is not one of them"); no scenario covers a restarting server.

**Module and class** - `harness/chat-ui/pane/hooks/health/server-health-client.ts` `askServer` (every `CddToolFailed` becomes `tools-missing`) with `harness/chat-ui/pane/hooks/shared/cdd-tool.ts` `replyOf` (a reply that is not JSON is a `CddToolFailed`); the still-running answer comes from `harness/mcp/mcp_server.py` `_ToolCalls` (`structuredContent.still_running`), which the module card says is how a client should recognise it. The wait is `McpHost.restart` / `harness/mcp/restart_gate.py` `_RestartGate.restarting`.

**Severity** - misleading message (wrong mark and wrong fix; Reconnect is not offered in this state, only Run install).

**Steps**
1. Sandbox server: `CDD_HOME=C:\dev\_et\after-1-2-1\bolt\cdd_home CDD_SERVER_PORT=8921 PYTHONUTF8=1`, from the checkout copy `python -m harness.mcp`; project `work/proj` (a git repo with its main session).
2. Over MCP HTTP (`X-CDD-Project: ...\work\proj`), at t=0: `session.guidance_selection_after {"version": 999, "session": "main"}` (the waiting read the chat bar always holds open); t=1 s: `cdd.restart {}`; t=2.5 s: `server-health.report {}`; t=3 s: `GET /ping` and `cdd.ping`.
3. Feed that answer to the bar: in a sandbox copy of `harness/chat-ui/pane`, a plugin test (`claude plugin test pane`) whose `mcp.call` answers `server-health.report` with `{content: [{type: 'text', text: <the sentence>}], structuredContent: {still_running: {...}}}`, then `$.prompt.submit(...)` (which runs `refreshHealth`) and mount `AbovePrompt`. Test file: `C:\dev\_et\after-1-2-1\bolt\pane\hooks\health\bolt-health.test.ts`.

**Expected** - A server that is up but busy restarting reads as up (or as restarting / still answering), never as missing tools; `server-health.report` is in the tool list the whole time.

**Actual** - Step 2: `/ping` `{"ok":true,...}` and `cdd.ping` `pong` at once; `server-health.report` after 10.3 s, `isError=False`: "server-health.report is still running after 10 seconds; it was not started again. ..."; the long-poll ended at 25.3 s and the restart answered at 26.0 s. Step 3: the stored health is `{"connection":"tools-missing","problem":"server-health.report is still running after 10 seconds; ...","toolCount":290}` and the panel draws "Tools missing / 290 loaded, server-health.report is not one of them." with Details and Run install. The same misreading happens for any tool failure of the report (an `isError` such as ProjectNotNamed), each shown as "tools missing".

**Tier that should catch it** - unit, a plugin test beside `server-health-client.ts` with a still-running answer (the client's tests were removed in 8c56ab052, so nothing plays the health mark now); heavy for the server half, a restart held by a running long call. The chat bar's own waiting read makes every restart from a chat with the bar open take up to 25 s.

## Triage (Splice)

**Confirmed. Severity: misleading message.**

- Reproduced the server half in `C:\dev\_et\after-1-2-1\splice` (server on 8981 from a checkout copy): with `session.guidance_selection_after {"version": 999}` held open and `cdd.restart` called a second later, `server-health.report` answered after 10.3 s, `isError=False`, with the still-running sentence and `structuredContent.still_running`; `/ping` answered at once; the long poll ended at 25.4 s and the restart at 26.3 s (`tools: 293`). Fed that exact reply to the bar in a plugin test, the stored health read `tools-missing`.
- Flow: the restarting server was run for real (Flow A, above); the bar's reading of its reply is held in the bar's plugin test tier with the reply shape captured from that run.
- Fix, in my files: `harness/chat-ui/pane/hooks/shared/cdd-tool.ts` throws `CddToolStillRunning` (a `CddToolFailed`, so every other caller still shows the sentence as before) for a reply flagged `structuredContent.still_running`; `harness/chat-ui/pane/hooks/health/server-health-client.ts` reads it as a new connection state, `busy`: the mark keeps the report read before it, says "Busy - plugin:cdd:cdd is up and still running server-health.report, as while it restarts", offers no Run install, and reads the health again after 5 s, when the server hands over the report it kept. A reconnect reads busy as not ready and tries again. Wording in `server-health-wording.ts`, look in `server-health-view.tsx`, state in `types/index.d.ts`.
- Tests: `harness/chat-ui/pane/hooks/health/server-health-client.test.ts` (still running reads busy, not tools missing; read again shortly and shows connected; a reconnect tries again until the report comes; the Busy headline).
- Not mine, left: the restart's wait for the bar's own 25 s long poll (`harness/mcp/restart_gate.py` `_RestartGate.restarting`, `McpHost.restart` in `harness/mcp/mcp_server.py`, Patch). Also left: any other `isError` answer of the report (such as ProjectNotNamed) still reads "Tools missing" though the tool is listed; telling those apart needs its own state and wording, so it is noted for the lead rather than widened here. No scenario covers a restarting server; one belongs under Display Server Health Mark in `story_tests/move-work-forward-from-chat-bar/` (not my files).

## Triage (Patch) - the server half

**Confirmed, misleading message (medium), as Splice triaged it.** The server half: `McpHost.answer` put every call through `_RestartGate.running_call`, and `restarting` waited for all of them, so the chat bar's own `session.guidance_selection_after`, a call that only waits for news for up to 25 seconds, held every restart, and every call made meanwhile, for the rest of its wait.

**Flow A** (a restart past a call that waits for news was never run): run in process against a real host in `harness/mcp/restart_news_wait_heavy_spec.py` (an example toolset, `harness/mcp/_examples/news_wait`, holds a call open for 20 seconds; the restart answers in well under 10 and leaves the call waiting), seen failing without the fix; then unit examples in `harness/mcp/restart_gate_spec.py` (a restart starts without waiting for a call that waits for news; such a call made while a restart runs still waits for it).

**Fix** - a new annotation, `@waits_for_news` (*WaitsForNews*, `harness/mcp/mcp_annotations.py`), for an operation that holds its call open only to wait for news. `ProjectToolsets.waits_for_news(name)` reads it, and `McpHost.answer` enters such a call through `_RestartGate.waiting_for_news`, which waits for a running restart but is not counted by the next one. Docs: `harness/mcp/.context/module-context.md`, `mcp-model.md`.

**Needs a file Patch does not own** - the annotation must go on the chat bar's long-poll, `Session.guidance_selection_after` in `space/session/session.py` (Tack's): add `@waits_for_news` above `@long_call`, importing it from `harness.mcp.mcp_annotations`. Until that one line lands, a restart still waits for that read. Its body (`GuidanceSelection.wait_past`) only waits and reads `session.json`, importing nothing as it runs, so it is safe to let a restart run around it.

(This file was copied into Patch's worktree from main, where Splice triaged it; the lead's merge keeps one copy.)
