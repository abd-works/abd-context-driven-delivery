# Connectivity, install and shared-server failures: four themes, one fix each (2026-12-07)

Sources searched: both repositories' `.sessions` (debug reports, backlog, `_complete`, exploratory-testing defects), the stable and dev server logs (Dec 1–7), the GitHub issues, and `git log --all`. There were 21 distinct failures, listed at the end. Each comes from one of four themes. Each theme gets one fix that removes the cause, not a patch for each symptom.

## Theme 1 — The server a chat talks to goes away

**What happens.** Each chat talks straight to the lane's cdd server process. That process restarts on every repin, `cdd.restart` and watchdog kill: 225 times in 7 days on the dev lane alone. Everything a chat had with it goes with it:
- calls in flight are cut off (about 2,030 `ServerStopping`, 403 `LaneRestarted`, 377 connection resets, 445 cut off);
- its MCP session is answered 404, which leaves the plugin with 0 tools (#147);
- its project is guessed again on each call (252 `ProjectNotNamed`);
- connect.py fails while the swap runs, and the server answers 401, which Claude Code reads as a sign-in.

The watchdog makes it worse: a server busy on graph work misses its 2-second `/ping` and is killed (62 kills).

**The fix: a front door that never restarts.** The lane's port is owned by a small, stable front process that holds no CDD code. It keeps each chat's MCP session and project, and forwards calls to the server behind it. A restart starts a new server behind the front door, waits until it answers, switches the forwarding to it, and lets the old one finish its calls. A call made during the switch waits for the new server instead of failing, and a read is retried once if it was cut. The front door decides whether the server is alive from a heartbeat file the server writes, so a busy server is never killed. Chats, connect.py, the board and the apps only ever see the front door, which is always there.

*Failures this removes: 1, 2, 3, 4, 7, 8, 9, and 6's 401 below. Already done toward it: KeptSessions, which resumes a session after a restart (6c20b37b4, d490cf078). The front door takes its place.*

## Theme 2 — Starting and stopping processes from inside a chat

**What happens.** Every start of a server or background run comes from inside a chat's Windows job, which refuses breakaway. So the start goes through WMI, waits up to 60 seconds and fails when WMI is stuck (147 WMI starts, 47 timeouts; the dev server could not start today). Stopping is guessed too: `connect.py --start` kills any process holding the port, even another program's. An install fails when a live process holds files it copies over.

**The fix: one launcher, outside every job, that owns starting and stopping.** A per-user launcher is created once by the installer, for example a scheduled task. It starts every server and background run, records each process id in its lane's pid file, and stops only the processes named there. Nothing CDD starts goes through WMI, and nothing kills a process it did not start.

*Failures this removes: 5, 6, 13, 15.*

## Theme 3 — What a lane runs is not one known version

**What happens.**
- A lane is copied over a live folder.
- A lane is pinned from a working copy with uncommitted files (128 `ModuleNotFoundError`, #130), or with a module that fails to import.
- The mods (the chat bar and the queue) come from one commit and the server from another, so they call tools it doesn't have (#105, #106, `ToolNotEnrolled`).
- Files are written in place, so a full disk leaves `session.json` corrupt.

**The fix: each lane runs one checked, versioned build.** A pin builds a new folder for the commit (`runtime-<commit>`), never from uncommitted files. It imports every toolset there in a separate Python, and swaps the lane to the new folder only when all of them import. The server and the mods carry that same commit, and the chat bar names a mismatch instead of failing on a missing tool. Every file CDD keeps (session.json, the queue, server.json) is written to a temporary file and then renamed over the old one.

*Failures this removes: 10, 11, 12, 13, 20.*

## Theme 4 — Chats are reached through guesses

**What happens.** A message to a busy chat is typed into its prompt box, refused (`no_composer`), and lost without the sender hearing. A closed chat stays in `chats.list` and keeps its ticket (#137).

**The fix: a list of live chats, each with a mailbox.** A chat is listed while its check-in heartbeat is fresh, and leaves the list, freeing its ticket, when the heartbeat stops. Every message goes into the chat's mailbox and is delivered when the chat's turn ends. The sender gets a receipt when it is delivered, or a failure naming why.

*Failures this removes: 17, 18.*

## Every failure found

| # | Symptom | Theme | Recorded | Fixed so far |
|---|---|---|---|---|
| 1 | plugin:cdd:cdd connected with 0 tools after a restart | 1 | #147 | Patched by KeptSessions |
| 2 | "Dynamic Client Registration rejected" during an install | 1 | install-failures.md | Partly |
| 3 | Calls cut off around restarts | 1 | Thousands of log lines | No |
| 4 | Watchdog kills a busy server | 1 | 62 stops, #114 | No |
| 5 | WMI start hangs 60 s | 2 | 194 log lines, #145 | No |
| 6 | server-health.report held a thread 60 s | 2 | #145 | Off the request thread |
| 7 | Bar shows "{} is not iterable" or "not connected" after a restart | 1 | #111, #112 | Patched |
| 8 | Health panel wrong during a restart | 1 | bolt-03…06 | Partly |
| 9 | Chat gets the wrong project, `ProjectNotNamed` | 1 | 252 log lines | Came back |
| 10 | Mod calls a tool its server lacks | 3 | #105, #106 | Came back |
| 11 | Dev lane serves stale or broken code | 3 | #130, 200 import errors | Partly |
| 12 | Installer SyntaxError from the wrong Python | 3 | install themes | Fixed |
| 13 | Install fails with WinError 32, 183 or 5 | 2, 3 | install themes | Partly |
| 14 | Board retried connect.py with console windows | 1 | 2026-12-07 | Patched |
| 15 | `connect.py --start` kills another program's server | 2 | bolt-01, bolt-02 | No |
| 16 | "python.exe not found" for a missing folder | 1 | pixel-04 | Fixed |
| 17 | Message lost as no_composer | 4 | chat-ui-defects.md | No |
| 18 | Closed chat stays in chats.list | 4 | #137 | No |
| 19 | Server starved by long graph calls | 1 | ~15 issues | Mostly; the front door stops it causing kills |
| 20 | session.json corrupt when the disk is full | 3 | 20 log lines | No |
| 21 | Chat bar gone after a reinstall | — | Nov 13, 19 | Fixed |
