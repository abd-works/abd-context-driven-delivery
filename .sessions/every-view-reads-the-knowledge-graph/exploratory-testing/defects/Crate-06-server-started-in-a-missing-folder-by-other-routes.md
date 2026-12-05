# Crate-06: A cdd server is still started in a folder that no longer exists by routes other than the install

- **Title** - Crate-04's fix stops `scripts/install.py` before it writes anything when the cdd home serves a checkout that was deleted. Every other route that starts the server still started it in that folder: the chat-start hook (`connect.py --start`), `cdd.restart`, and a repin or update. On Windows the start failed with a raw `NotADirectoryError: [WinError 267]` that names no folder.
- **Charter** - 6, Install publishes what changed. Found by Wrench while fixing Crate-04 (card 040b4f812c35).
- **Reporter** - Wrench
- **Module and class** - `harness/process/server_daemon.py` *ServerDaemon.spawn*, which ran `BackgroundStart(...).run(command, self._folder(), env)` without checking that the folder exists. `harness/mcp/mcp_daemon.py` *McpDaemon._folder* answers `home.source`, the served checkout.
- **Severity** - misleading message (the start fails, and the error names no folder and no repair)

## Triage (Wrench)

- **Status** - confirmed from the code: every start goes through *ServerDaemon.spawn*, and only the install checked the folder.
- **Fix** - *ServerDaemon.spawn* no longer starts a server whose folder to run in is gone. It logs a line and raises *ServerFolderMissing*, which names the folder and the repair (`python scripts/install.py --pin-runtime` or `--serve-from-checkout` from a checkout that exists). The fix covers every daemon (the cdd server and the hook daemon) on every route.
- **Test** - `harness/process/server_daemon_spec.py`, "a long-running server whose folder to run in no longer exists".
- **Not done** - none of the routes turns *ServerFolderMissing* into a message of its own. The chat-start hook and `cdd.restart` show the error's own text, which now names the folder and the repair.
