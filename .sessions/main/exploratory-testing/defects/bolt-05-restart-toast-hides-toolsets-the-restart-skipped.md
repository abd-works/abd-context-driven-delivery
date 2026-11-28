# bolt-05: the chat bar's restart says "restarted with 292 tools" when the restart dropped a toolset that failed to load

**Title** - `cdd.restart` answers which toolsets it could not load (`"exceptions": [{"tool": "harness.diagnostics.server_health:ServerHealth", "reason": "invalid syntax (server_health.py, line 63)"}]`), but the chat bar's restart button reads only the tool count and toasts "cdd server restarted with 292 tools" as a success; the server-health tool is now gone from the server, and the person is not told why.

**Charter** - Bolt, theme 2 (chat bar reconnect, server health, ping and restart). **Tester** - Bolt.

**Story** - Move Work Forward From Chat Bar / Check CDD Server Health In Chat Bar: "Restart Parts From Chat Bar" has no scenarios yet (the sub-epic's evidence note says so). No scenario covers a restart that skips a toolset.

**Module and class** - `harness/chat-ui/pane/hooks/chat-bar/chat-bar-client.ts` `restartServer` (`interface RestartData { tools: number }`; toast `cdd server restarted with ${restarted.tools} tools`). The answer comes from `harness/mcp/mcp_server.py` `McpHost.restart`.

**Severity** - misleading message.

**Steps**
1. Sandbox server on 8921 from the checkout copy (`CDD_HOME=C:\dev\_et\after-1-2-1\bolt\cdd_home`). In the copy, append the line `def oops(:` to `harness/diagnostics/server_health.py` (an edit half made, as a person editing CDD while the server serves it from disk).
2. Over MCP HTTP: `cdd.restart {}`, then `tools/list`, then `server-health.report {}` from a project (`work/proj2`).
3. Press the restart button (↻, `restart-button`) on the chat bar; read `restartServer` for what it shows.

**Expected** - The bar says the restart left out a toolset, naming it and its reason (the answer already holds both), on the failure line or in the toast, since the person pressed restart to pick up an edit and the edit broke the server's health tool.

**Actual** - Step 2: `{"is_restarted": true, "tools": 292, "exceptions": [{"tool": "harness.diagnostics.server_health:ServerHealth", "reason": "invalid syntax (server_health.py, line 63)"}]}`; `tools/list` has 292 tools and no `server-health.report`; `server-health.report` answers `ToolNotEnrolled: server-health.report is not a tool the cdd server publishes`. Step 3, by the code: the toast reads "cdd server restarted with 292 tools"; `exceptions` is never read. (I could not draw the restart button in a plugin test without a session on the board, so the bar half is read from the code, not run.)

**Tier that should catch it** - unit, a plugin test pressing `restart-button` with a `cdd.restart` answer holding exceptions; no test covers the restart button.

## Triage (Splice)

**Confirmed. Severity: misleading message.**

- Reproduced in `C:\dev\_et\after-1-2-1\splice` (server on 8981 from a checkout copy): with `def oops(:` appended to the copy's `harness/diagnostics/server_health.py`, `cdd.restart` answered `{"is_restarted": true, "tools": 292, "exceptions": [{"tool": "harness.diagnostics.server_health:ServerHealth", "reason": "invalid syntax (server_health.py, line 62)"}]}` and `server-health.report` then answered `ToolNotEnrolled`. The line was removed and the server restarted clean (293 tools) afterwards.
- The bar's half, which Bolt read from the code, is now played: a plugin test draws the chat bar on a board with a main session (stubbing `board.overview` and `ticket.overlay_choices`), presses `restart-button` with that captured answer, and saw "cdd server restarted with 292 tools" toasted and no failure before the fix.
- Flow: the restart answer was run for real (Flow A, above); the bar's reading of it is held in the bar's plugin test tier with the answer captured from that run.
- Fix: `harness/chat-ui/pane/hooks/chat-bar/chat-bar-client.ts` `restartServer` reads `exceptions`; when any toolset was left out, the failure line reads "The cdd server restarted with 292 tools, leaving out what did not load: harness.diagnostics.server_health:ServerHealth: invalid syntax (server_health.py, line 62)", with its Fix, instead of the success toast. A restart that loaded everything toasts as before. The failure context now says Restart on the chat bar, where the button is.
- Tests: `harness/chat-ui/pane/hooks/chat-bar/restart-server.test.ts` (names the toolset and its reason on the failure line; no plain success toast; a clean restart toasts its tools and shows no failure).
