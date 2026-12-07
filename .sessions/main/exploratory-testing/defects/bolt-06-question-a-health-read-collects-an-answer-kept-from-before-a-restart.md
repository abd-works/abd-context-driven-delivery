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

## Triage (Splice)

**Confirmed (seen again by chance). Severity: question, answered below as a recommendation; nothing changed.**

- Seen in `C:\dev\_et\after-1-2-1\splice` while reproducing bolt-01: a `server-health.report` from `work/proj` answered still running during a restart (bolt-03's steps); some minutes later, after another `cdd.restart` and a change to the Kanban app's port file, the next identical call answered at once with the report from before both (every app `not installed`), and only the call after it read the server as it was (`Kanban running 8983`).
- Where it lives: `harness/mcp/mcp_server.py` `_ToolCalls`, the kept outcome, and `McpHost.restart`, which keeps it across the swap (Patch's files). `harness/diagnostics/server_health.py` `ServerHealth.report` only builds the report; it cannot tell that its answer is being handed out late.
- Recommendation: yes, drop it. (1) `McpHost.restart` should drop every kept outcome: each was computed by code the restart has just replaced, and a call made after the restart is asking the new code. A unit spec for `_ToolCalls` across `McpHost.restart` holds it. (2) For reads of live state, an outcome kept longer than a short time (about as long as the client waits, say 30 seconds) should be dropped and the call run again rather than handed over; the health report is the read that needs it most, since the chat bar polls it and draws apps green from it.
- Effect on the bar now: after bolt-03's fix, a bar that got "still running" reads again 5 seconds later and collects the outcome while it is seconds old, which is the use the keep is for. A bar whose read was cut off without that answer, such as a chat closed mid-read, still leaves an old outcome for the next identical call until (1) and (2) are done.
