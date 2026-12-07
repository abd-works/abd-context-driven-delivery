# Install failures

## 2026-11-13 ~19:12: install.py from the Load story editor UI chat

- **Ran:** `python scripts/install.py --ide Claude`, by hand from the Load story editor UI chat (desktop app), to regenerate the language adapters after merging `integrate-practice-content-editor-apps` into main.
- **Checkout:** `C:\dev\abd-context-driven-delivery`, branch `main`, mid-merge (merge of `8badc6467` into `3404eaf9d`, later committed as `7a6dbab88`). `~/.cdd/runtime.json` commit: `3404eaf9d`.
- **Error:**

  ```
  harness.installation.installer.ToolsetInstallFailed: install failed for <class 'cdd_guidance.actions.diagnose.diagnose.Diagnose'>: Error: [('C:\\Users\\thoma\\.cdd\\runtime\\harness\\chat-ui\\pane\\hooks\\health\\open-app-client.ts', 'C:\\Users\\thoma\\.cdd\\claude-plugins\\cdd-board\\hooks\\health\\open-app-client.ts', '[WinError 32] The process cannot access the file because it is being used by another process')]
  ```

  The merge deleted `open-app-client.ts`; the running chat bar mod still held the published copy open, so the plugin copy could not replace it.
- **Tried:** ran the same install again a few seconds later; it succeeded. Cleared.
- **Diagnostics:** `/harness-diagnostics-agent-tools-diagnostics` not run: this chat's cdd MCP connection was down (its header helper had failed, so Claude Code fell back to OAuth: "Dynamic Client Registration rejected (HTTP 404)"). Themes updated from logs alone.

## 2026-11-13 ~18:13–19:30: this chat lost the cdd server

- **Symptom:** the chat bar showed `The board did not answer: cdd-board: $.mcp.call: no connected MCP tool "board.overview" on a server named "plugin:cdd:cdd"`; `/reload-plugins` did not bring it back. The session's MCP status said `plugin:cdd:cdd: "Dynamic Client Registration rejected (HTTP 404): Not Found"`.
- **Runtime:** pinned to `3404eaf9d`; checkout and origin/main at `7a6dbab88`.
- **Cause:** the cdd plugin's `headersHelper` (`~/.cdd/connect.py`) exits with an error, printing no headers, when it cannot read the runtime it imports, such as while an install is swapping `~/.cdd/runtime` (last swapped 18:13, server restarted 19:17). The request then reaches `127.0.0.1:47800/mcp` without `X-CDD-Project`, the server answers 401, and Claude Code treats the 401 as an OAuth challenge: `/.well-known/oauth-protected-resource` is 404, so registration fails and the server is marked failed for the chat.
- **Tried:** ran the helper by hand (works, 1.5 s); probed the server with the header (200, `board.overview` listed); reinstalled, pinning the runtime to `7a6dbab88`; asked the person to `/reload-plugins`.

## 2026-11-13 ~19:50: install.py from the CDD main session chat

- **Ran:** `python scripts/install.py --ide Claude`, by hand from the CDD main session chat, after pulling origin/main and committing the 400 / connect.py fix.
- **Checkout:** `C:\dev\abd-context-driven-delivery`, branch `main`, commit `6f2a51c7a`. `~/.cdd/runtime.json` commit before: `7a6dbab88`; after: `6f2a51c7a` (the pin itself succeeded).
- **Error:**

  ```
  File "scripts\install.py", line 110, in _write_runtime_adapters
    shutil.copytree(source, target)
  FileExistsError: [WinError 183] Cannot create a file when that file already exists: 'C:\Users\thoma\.cdd\runtime\.claude\language-adapters'
  ```

  `shutil.rmtree(target, ignore_errors=True)` removed the files but not the folders (`PermissionError: [WinError 5] Access is denied` on `...\typescript\harness\chat`), which a process started from the runtime still held open, so the copy found the folder there. The runtime's language adapters were left empty, so any app started from the runtime could not import `@cdd/cdd-connection`.
- **Tried:** `copytree(..., dirs_exist_ok=True)`, so the copy writes into folders that are still held; and the copy now runs on every install from the checkout the runtime serves, not only on the install that pins it, so the next install repairs a pin whose copy failed. Reinstalled: cleared, `runtime language adapters: copied`.
- **Diagnostics:** `/harness-diagnostics-agent-tools-diagnostics` not run: this chat's cdd MCP connection is down (the 401 / OAuth failure above), so the MCP call cannot be made until `/reload-plugins`. Themes updated from logs alone.

## 2026-11-27: install-latest ran under the wrong Python

- **Ran:** `python scripts/install-latest.py`, from `/install-latest` in a Claude Code chat on the main checkout.
- **Checkout:** `C:\dev\abd-context-driven-delivery`, branch `main`, commit `babac3c18`; `~/.cdd/runtime.json` commit `babac3c18`, python `.venv\Scripts\python.exe`.
- **Error:** step 1 passed (`v1.2.1: already up to date`); the import of `harness.hooks` then failed before step 2:

  ```
  File "harness\agent_tools\agent_tools.py", line 25
    type CollectionEntry = object
         ^^^^^^^^^^^^^^^
  SyntaxError: invalid syntax
  ```

  The bare `python` on PATH was Python 3.11.15 from another tool's virtual environment (`C:\Users\thoma\AppData\Local\hermes\hermes-agent\venv\Scripts\python`), which comes first on PATH. The project requires Python 3.12 or later (`requires-python = ">=3.12"`), and the `type` statement is 3.12 syntax. `install-latest.py` runs `install.py` with `sys.executable`, so it keeps whatever interpreter started it.
- **Tried:** ran `.venv\Scripts\python.exe scripts\install-latest.py`, the interpreter `runtime.json` pins.
  Cleared: all script steps passed, diagnose_install green, every channel delta 0.
- **Diagnostics:** `/harness-diagnostics-agent-tools-diagnostics` not run: the traceback showed the cause, the shell's interpreter. The cdd server and this chat's MCP connection stayed healthy throughout.

## 2026-12-07 — stable pin left the server down: the launcher did not start it

- `install.py --ide Claude --pin-runtime` at 4cd604e92 built and checked `runtime-4cd604e92b72`, switched `~/.cdd/runtime.json` to it, stopped the old server, then failed: `OutsideJobStartFailed: could not start pythonw.exe -m harness.mcp --port 47800 outside the caller's Windows job: Task Scheduler did not run the launcher in 10 seconds`. The install still exited 0.
- Every chat lost stable (plugin:cdd:cdd ECONNREFUSED). `schtasks /query /tn "CDD Launcher"` itself hung over 2 minutes; six small pythonw.exe processes were left running.
- Repaired by hand: started `pythonw -m harness.mcp --port 47800` from the build with CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS (breakaway was allowed); it answered /ping at once.
- Theme 2 (launcher). Two causes to fix: a pin must not stop the running server until the new one is started and answers (or must start the old one again when the start fails), and a failed start must fail the install, not exit 0. The launcher's 10-second wait on Task Scheduler is not reliable; a direct breakaway start, tried first, worked here.
