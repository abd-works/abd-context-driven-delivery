# bolt-06 (question): a health read collects a report kept from 25 minutes earlier, from before a restart, as if it were current

**Title** - A `server-health.report` call that was answered "still running" keeps its outcome until the next identical call; that next call, made 25 minutes and two restarts later, got the old report back at once (apps as they were then, and the tool itself no longer published), and only the call after it read the server as it is now.

**Charter** - Bolt, theme 2 (chat bar reconnect, server health, ping and restart). **Tester** - Bolt.

**Story** - no scenario covers this. The behaviour is the one `harness/mcp/.context/module-context.md` describes for every tool ("the run's outcome, its value or its failure, is kept until the next identical call collects it, however late that call comes"); the question is whether a read that reports live state, such as the health report the chat bar polls, should get a kept answer that old.

**Module and class** - `harness/mcp/mcp_server.py` `_ToolCalls` (the kept outcome); read by `harness/diagnostics/server_health.py` `ServerHealth.report` and the chat bar's `refreshHealth`.

**Severity** - question.

**Steps**
1. Sandbox server on 8921, project `work/proj`. Hold a restart behind a long call so `server-health.report` answers "still running after 10 seconds" (the steps of bolt-03), then let it finish.
2. About 25 minutes later, put `def oops(:` at the end of the copy's `harness/diagnostics/server_health.py` and `cdd.restart` (answer: 292 tools, ServerHealth skipped).
3. `server-health.report {}` from `work/proj` (same arguments, same project as step 1), then again.
4. The same call from a project that never made it, `work/proj2`.

**Expected** - (to be decided) a health read answers the server as it is now; a kept outcome older than a restart, or older than some seconds, is dropped.

**Actual** - Step 3, first call: `isError=False` and the full report from step 1 (the client even warns `Tool server-health.report not listed by server`); second call: `ToolNotEnrolled: server-health.report is not a tool the cdd server publishes`. Step 4: `ToolNotEnrolled` at once. A chat bar whose read was cut off during a restart would draw app states from whenever that read ran, green for an app that has since stopped, until its following read.

**Tier that should catch it** - unit for `_ToolCalls` (a kept outcome across `McpHost.restart`), if the answer is that it should not be kept.
