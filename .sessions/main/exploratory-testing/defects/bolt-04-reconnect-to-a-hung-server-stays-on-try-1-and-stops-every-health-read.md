# bolt-04: Reconnect to a hung cdd server stays on "Try 1 of 3" and stops every later health read

**Title** - When the cdd server holds its port but does not answer (a paused or hung process), pressing Reconnect leaves the bar on "Reconnecting - Waiting for plugin:cdd:cdd to answer. Try 1 of 3." with no button, for as long as the host takes to give up on that one call; meanwhile every health read that a prompt or a finished turn starts is skipped, because `refreshHealth` returns at once while a reconnect is under way, so the bar cannot recover even after the server comes back.

**Charter** - Bolt, theme 2 (chat bar reconnect, server health, ping and restart). **Tester** - Bolt.

**Story** - Move Work Forward From Chat Bar / Check CDD Server Health In Chat Bar / Reconnect CDD Server, scenario "Stop after three tries" ("after Try 3 of 3 the headline reads Disconnected again, and Reconnect and Run install are still offered"); the tries are 2 s apart (`RECONNECT_WAIT_MS`), so the whole reconnect is meant to end in seconds.

**Module and class** - `harness/chat-ui/pane/hooks/health/server-health-client.ts` `reconnect` (awaits `askServer` with no time limit of its own) and `refreshHealth` (`if (connection === 'reconnecting' && attempt > 0) return`).

**Severity** - blocks work (the health panel is stuck with no button until the host's own MCP call time limit passes; a new chat is the only way out that the bar offers).

**Steps**
1. Server side, a hung server: sandbox server on 8921 (`CDD_HOME=C:\dev\_et\after-1-2-1\bolt\cdd_home`), suspended with `NtSuspendProcess` (`python suspend.py <pid> suspend`). `curl -m 5 http://127.0.0.1:8921/ping` times out (exit 28); an MCP `server-health.report` call times out on the client's own limit (15 s `httpx.ReadTimeout`): the server accepts the connection and never answers.
2. Bar side, in a sandbox copy of `harness/chat-ui/pane`, plugin test `C:\dev\_et\after-1-2-1\bolt\pane\hooks\health\bolt-health.test.ts`, test "a reconnect whose call never comes back": stored health `disconnected`; `mcp.call` for `server-health.report` answers a promise that does not settle (as a call to the hung server does); mount `AbovePrompt`, press `health-reconnect`; then `$.prompt.submit(...)` (which runs `refreshHealth`); mount again. Run `claude plugin test pane`.

**Expected** - The reconnect gives each try a time limit of its own, moves on to Try 2 and Try 3, and ends Disconnected with Reconnect and Run install offered again, within seconds; a prompt or turn in the meantime does not leave the mark stuck.

**Actual** - Stored health stays `{"connection":"reconnecting","attempt":1,...}`; the panel reads "Reconnecting / Waiting for plugin:cdd:cdd to answer. Try 1 of 3." with no Reconnect button; the prompt submitted after it made no health call (calls before submit 1, after 1). The press itself never returns.

**Tier that should catch it** - unit, a plugin test beside `server-health-client.ts` with an `mcp.call` that never settles; the client's tests were removed in 8c56ab052, and the scenarios' tries were only ever played with calls that fail at once.

## Triage (Splice)

**Confirmed. Severity: blocks work.**

- Reproduced in `C:\dev\_et\after-1-2-1\splice` (server on 8981 from a checkout copy, `CDD_HOME` there): with the server suspended (`suspend.py <pid> suspend`), `curl -m 5 /ping` exits 28 and an MCP `server-health.report` call ends only on the client's own read time limit (`httpx.ReadTimeout`). In the bar, a plugin test whose `mcp.call` never settles keeps the press waiting and the mark on "Try 1 of 3"; the three new tests failed on their 5 s limit before the fix.
- Flow: the hung server is a boundary seen for real (Flow A, run above by hand, as Bolt did); the bar's side of it, a call that never settles, is held in the bar's plugin test tier, which is the tier that can play the mark.
- Fix: `harness/chat-ui/pane/hooks/health/server-health-client.ts` `askServer` races the report against a 12 s time limit on the engine's clock (`after` in `hooks/shared/clock.ts`, now generic in its answer). A report that does not come in time reads as disconnected, so a reconnect moves on to Try 2 and Try 3 and ends Disconnected with Reconnect and Run install offered, and the `refreshHealth` guard is held only while the tries run. The limit is longer than the 10 s after which a busy server answers "still running", so a busy server answers first.
- Tests: `harness/chat-ui/pane/hooks/health/server-health-client.test.ts` (gives up after the third try; ends disconnected with Reconnect offered; a prompt after it reads the health again).
- Left as is: a reconnect cut off by the mod reloading between tries would leave `attempt > 0` stored, and `refreshHealth` would skip until the next Reconnect press. Not seen in a run; noted for the lead.
