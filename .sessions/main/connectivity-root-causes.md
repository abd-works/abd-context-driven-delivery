# Connectivity, install and shared-server failures: root causes (2026-12-07)

Sources searched: both repositories' `.sessions` (debug reports, backlog, `_complete`, exploratory-testing defects), the stable and dev server logs (Dec 1–7), the GitHub issues, and `git log --all`.

## Root causes, ranked by how much each hurt

1. **Restarts lose calls.** Every repin, `cdd.restart` or watchdog restart drains the server, then kills it before a new process answers (`harness/mcp/restart_gate.py`, `tool_calls.py`, `server_lanes.py`). Every chat call made in between fails. The logs show about 2,030 `ServerStopping` failures, 403 `LaneRestarted`, 377 connection resets, and 445 calls cut off on the dev lane. The dev lane stopped 225 times in 7 days, 95 of them on Dec 7. After a restart the chat's old MCP session was answered 404, leaving the plugin with 0 tools (#147). **#147 is fixed in 6c20b37b4 and d490cf078.** The rest of this cause is still open.
   - Fix: restart by handover. Start the new process, wait until it answers, move the port to it, then let the old one drain. Retry idempotent reads (check_in, overview, guidance_selection_after) once in the lane forwarder.
2. **The shared interpreter starves, and the watchdog kills it.** Graph builds and reads run on server threads and hold Python's global interpreter lock (about 15 issues: #113, #116, #117, #119…#141). A starved server misses its 2-second `/ping`, and the watchdog kills it: 62 kills, including 3 today. That feeds cause 1.
   - Fix: decide liveness from a heartbeat the server writes, not from `/ping` through a busy interpreter. Never kill a server whose heartbeat is fresh. Move heavy work to worker processes.
3. **The chat's project is guessed on each call** (`mcp_server.py:719`): 252 `ProjectNotNamed` errors, and it came back after the Nov 29 fix.
   - Fix: keep the project per MCP session id beside `KeptSessions`, so a restart or a later guess can't change it.
4. **Starting a process from inside a chat's Windows job.** Breakaway is refused, so the start goes through WMI with a 60 s timeout (`harness/process/process.py`): 147 WMI starts and 47 timeouts.
   - Fix: a launcher created once outside any job, such as a per-user scheduled task.
5. **Lanes mixed up, or serving stale code.** Mods call tools their server doesn't have (#105, #106, 16 `ToolNotEnrolled`). The dev lane was pinned from uncommitted files (128 `ModuleNotFoundError`, #130).
   - Fix: pin from a commit, check that every toolset imports before the swap, and have the mods and the server check each other's version.
6. **The connect path fails hard** (mostly fixed): connect.py fails during a swap and the server answers 401; `--start` kills another program's server on the port.
   - Fix: connect.py never fails, and kills only the process id in its lane's own pid file.
7. **The install environment** (mostly fixed): the wrong Python, files locked during a copy, non-atomic writes when the disk is full.
   - Fix: install into a new folder for each commit and switch to it, and write files atomically.
8. **Chat messaging:** a message to a busy chat is lost as `no_composer`, and a closed chat stays in `chats.list` (#137).
   - Fix: queue the message until the turn ends and tell the sender it was delivered; drop a chat when its heartbeat stops.

## Every failure found

| # | Symptom | Root cause | Recorded | Fixed? |
|---|---|---|---|---|
| 1 | plugin:cdd:cdd connected with 0 tools after a restart | The server answered an old mcp-session-id with 404 | #147, graph-fixes debug-20261207T184633/T194100 | 6c20b37b4, d490cf078 |
| 2 | "Dynamic Client Registration rejected" during an install | connect.py failed during the runtime swap; the server answered 401 | install-failures.md 2026-11-13 | Partly; it came back as row 1 |
| 3 | Calls cut off around restarts | The server drains and is killed before a new one answers | Thousands of log lines | Reduced, still the most frequent failure |
| 4 | Watchdog kills a busy server | A 2 s `/ping` miss while the interpreter is busy | 62 stops, #114 | d94304de7 helped; came back |
| 5 | WMI start hangs 60 s | Breakaway refused inside the chat's job | 147 + 47 log lines, #145 | Off the request thread; WMI still times out |
| 6 | server-health.report held a thread for 60 s | As row 5 | #145 | a7987c67b |
| 7 | Bar shows "{} is not iterable" or "not connected" after a restart | Raw errors from `$.mcp.call` passed through | #111, #112 | ab8e7993f, 4f4ec5966 |
| 8 | Health panel wrong during a restart | A "still running" answer is read as missing tools | bolt-03…06 | Partly |
| 9 | Chat gets the wrong project, `ProjectNotNamed` | The project is guessed per call | 252 log lines | Came back after bff6ddd74 |
| 10 | Mod calls a tool its server lacks | Mods and server from different lanes or commits | #105, #106, 16 log lines | Came back |
| 11 | Dev lane serves stale or broken code | Pinned from uncommitted files | 200 import errors, #130 | Partly |
| 12 | Installer SyntaxError | Python 3.11 first on PATH | Install themes | eb0170af6 |
| 13 | Install fails with WinError 32, 183 or 5 | A live process holds files being copied over | Install themes | Partly |
| 14 | Board retried connect.py with console windows | No windowsHide, no backoff | 2026-12-07 | fe5abc77f, 6ac565441 |
| 15 | `connect.py --start` kills another program's server | Any answer to /ping other than "ok" counts as nothing there | bolt-01, bolt-02 | Open |
| 16 | "python.exe not found" for a missing project folder | WinError 267 named wrongly | pixel-04 | f8c6704ce |
| 17 | Message lost as no_composer | A fill into a busy chat's prompt box is refused | chat-ui-defects.md | Open |
| 18 | Closed chat stays in chats.list | Chats are never removed | #137 | Open |
| 19 | Server starved by long calls | Graph work runs on server threads | ~15 issues | Mostly closed; 5 still open |
| 20 | session.json corrupt | Disk full during a non-atomic write | 20 log lines | Open |
| 21 | Chat bar gone after a reinstall | A read threw outside the draw guard | Nov 13, Nov 19 | Fixed |
