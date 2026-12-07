# Bolt - charter 2: chat bar reconnect, server health, ping and restart

Sandbox `C:\dev\_et\after-1-2-1\bolt`: a `git archive HEAD` copy of the build in `checkout/`, `CDD_HOME=cdd_home` (installed with `serve_from` the copy), server on 8921, dummy listeners on 8923. The bar's TypeScript was run with `claude plugin test` on a copy of the mod in `pane/` (test file `pane/hooks/health/bolt-health.test.ts`). Notes of each try: `notes.md` there.

## Defects

| File | Severity | In short |
|---|---|---|
| bolt-02-chat-start-kills-a-web-server-that-answers-404-on-the-cdd-port.md | wrong result | `connect.py --start` reads a 404 from a program on the port as nothing answering, stops that program and takes its port; 200 text that is not JSON is refused loudly |
| bolt-03-health-reads-tools-missing-while-server-restarts.md | misleading message | a restart waits on the bar's own 25 s guidance read; health answers "still running", the bar shows amber "Tools missing" and offers Run install, not Reconnect, while ping says OK |
| bolt-04-reconnect-to-a-hung-server-stays-on-try-1-and-stops-every-health-read.md | blocks work | a reconnect call that does not come back leaves "Try 1 of 3" with no button, and every later health read is skipped |
| bolt-01-app-reads-running-when-another-program-holds-its-port.md | wrong result | an app reads `running` when any socket accepts on its port |
| bolt-05-restart-toast-hides-toolsets-the-restart-skipped.md | misleading message | the restart toast shows the tool count and ignores the toolsets the restart could not load (the bar half is read from the code, not run) |
| bolt-06-question-a-health-read-collects-an-answer-kept-from-before-a-restart.md | question | a kept "still running" outcome is handed back 25 min and two restarts later as the current health |

## What held

- Two `connect.py --start` at once on a stopped server start one server between them; a suspended server is stopped and replaced in about 9.5 s.
- `cdd.restart` keeps the MCP session working (list and calls after it).
- The bar: Disconnected offers Reconnect; three failing tries end Disconnected with Reconnect offered again; a server answering on try 2 reads connected and the session is read again.
- The real host throws on a down server (`$.mcp.call: no connected MCP tool ...`, per earlier debug logs), so the bar reads it as disconnected, not tools missing.

## Confusing

- Every answer that is not the report's JSON counts as "tools missing", whatever the cause (still running, ProjectNotNamed, any tool failure).
- `server-health.report` starts the heavy and e2e runs as a side effect (`start_due`) on the first worktree of the project's repository. From a sandbox `CDD_HOME` with an empty record, a health read on a project inside this repository would have started a test run in the person's main checkout, so I only read health on projects outside it.
- `server.json` keeps a killed server's pid until the next start.

## Not reached

- A server restarted on another port: the cdd plugin names a fixed port, so the chat cannot follow it.
- The Kanban page's "cdd server is not connected" band, and Update on the board.
- `app.open` (it would run npm install in the copy), and the hook server.
- The restart button in a live bar: it only draws with a session on the board.

## Where the risk still is

- The bar has no time limit on its own cdd calls (bolt-04), and a stuck reconnect also blocks the reads that would recover it.
- The restart gate holds every call while one long call runs. With several chats each holding a 25 s read, health and board reads fall into "still running" answers on every restart, and the bar reads those answers as failures.
- Health answers come only from port probes, so a stranger on a port reads as running (bolt-01) or gets stopped (bolt-02).
- The live-chat walks for the person: press Reconnect while the server is paused, press ↻ restart while another chat is open, and open Kanban while another program holds 8778.
