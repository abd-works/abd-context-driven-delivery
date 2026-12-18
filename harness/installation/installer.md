# Installer

## Install

Install annotated toolsets into the IDE path — skills, commands, rules, MCP, and hooks. `replace` wipes files from the previous install first.

Use slash **`/install`** (command — not a skill, not MCP). Deployed **commands** and **skills**:

- ``@agent_instructions`` with ``@mcp``: short docstring in the slash/skill file; MCP invoke tail (full instructions stay on the MCP prompt).
- ``@agent_tool`` **without** ``@mcp``: Shell invoke tail — ``scripts/{deploy_name}.py`` when present, else ``-c`` via ``ToolsetReference.parsed(...).made()`` (e.g. ``/install`` → ``scripts/install.py``). The tail names the Python that ran the install by its full path, not a bare ``python``, because the first ``python`` on PATH can be an older one another tool's virtual environment put there, and CDD's code does not import under a Python older than 3.12. A script under the person's home folder, such as a cdd runtime build's ``~/.cdd/runtime-<commit>/scripts/install.py``, is named from ``"$HOME/..."``, which PowerShell and Git Bash both expand, so a project that commits its IDE folder gets the same command from every machine it is installed on; a home folder named for one machine would come back with every pull from the other. The TypeScript connection (`cdd-connection.ts`) names the runtime and the Python from Node's `homedir()` for the same reason.

Every install writes `.gitignore` in the IDE folder with the files it keeps for one machine: `.install-state.json` (which holds the folder's whole path), `.install-lock`, and `diagnostics.json` (that machine's install history), and the staged and lock files a JSON write leaves beside them. It adds only the lines the file lacks, so a person's own lines stay. A project that committed these files before needs `git rm --cached` once for each.

``scripts/install.py`` checks the Python it runs under before it imports any of CDD (``scripts/supported_python.py``). Under one older than 3.12 it runs again, with the same arguments, under the checkout's ``.venv`` or the interpreter ``~/.cdd/runtime.json`` pins, and when neither is there it stops with exit code 3 and a message naming the places it looked.
- ``@agent_tool`` **with** ``@mcp``: MCP invoke tail on the same skill/command file (no Shell tail).

Every full install also re-deploys the Installer toolset last so the slash commands stay current.

A toolset annotated ``@language_adapter(language="typescript")`` also gets typed code under ``{install_path}/language-adapters/typescript/``, in the folders its source sits in: its data, a class that reads it, and a class that calls its MCP tools. A practice's node toolsets are written into the practice's own web package instead, ``cdd_guidance/practices/<practice>/web/generated/``, which git ignores, and reach the install's shared files as ``@cdd/...``; an install of another project writes no practice's files. `clean` removes these with the rest of the install, and `patterns-cdd-architecture` says how applications use them.

Every chat in every project talks to **one cdd server**, installed once under `~/.cdd/`. Install writes the IDE's user-level `cdd` entry as that server's URL, starts the server when none answers, and pins it to this checkout's current commit only on the very first install. A later install from any worktree leaves the serving code alone, so it never repoints every open chat at that worktree. To change what serves every chat, say so: `python scripts/install.py --pin-runtime` serves this checkout's current commit, and `python scripts/install.py --serve-from-checkout` serves this checkout as it is on disk, for working on CDD itself; after editing Python there, `cdd.restart` starts a new server on it behind the lane's front door, for every chat.

When install runs **inside** the cdd server itself, the installer skips standing up a second MCP host and starting the server, so it does not reload every toolset during an unrelated tool request.

**After install finishes, read the diagnostic report back to the user.** Every install run (*InstallRun*) ends by diagnosing what it deployed (install-channel counts and each registered channel's status only) and appends that diagnosis to `{install_path}/diagnostics.json` (for this repo, `.cursor/diagnostics.json`). It does not run guidance instruction or action probes — use `/guidance-diagnostics` for those. The CLI only prints reports that start with `!` (red); green and yellow stay in the log. Open the latest `installs[]` entry: give the overall `color`, paste the full `diagnose_install` `report` (channel deltas, any new/deleted items, **cdd server**, **hooks registered (events)**, **hook handlers (operations)**), and call out red or yellow. If you ran install in the shell, read that file or run `Installer(...).diagnose_install()` against the same install path — do not leave the user without the summary.

### When install fails

Treat every failed install as evidence, whoever ran it: `/install`, `python scripts/install.py` in a shell, the chat bar's **Run install**, or a reinstall another fix asked for. The same few causes come back across chats and weeks (a stale pinned runtime, a locked file, a missing header, a server that will not start), and they only show up as themes when every failure is written down in the same place.

1. **Log it in the session folder.** Append one entry to `install-failures.md` in the open session's folder, `.sessions/{session}/` at the repository root (`.sessions/main/` when no ticket session is open). Create the file when it is missing. Each entry holds:
   - the date and time, and who ran it (which command, from which chat or button);
   - the checkout it ran from, its branch and commit, and the commit in `~/.cdd/runtime.json`;
   - the error: the exception name and message, and the last lines of output that explain it, quoted as they appeared;
   - what you tried, and whether it cleared the failure; fill this in once you know.
   Log the failure before you start fixing it, so a fix that takes the chat somewhere else does not lose it.
2. **Hand the error to diagnostics.** Run `/harness-diagnostics-agent-tools-diagnostics` (MCP `agent-tools-diagnostics.agent_tools_diagnostics`) with the error in hand, and read its results under `agent_tools` in `diagnostics.json` in the install folder (`.claude/` or `.cursor/`). When the cdd server is itself what the install broke, the MCP call fails too: say so, as `mcp-fail-loud` asks, and carry on with step 3 from the logs alone.
3. **Look for themes across time.** Read every `install-failures.md` under `.sessions/` and `.sessions/_complete/`, the `installs[]` and `agent_tools` history in `diagnostics.json`, and the diagnostics you just ran. Group the failures by cause, not by wording: two stack traces from the same stale runtime are one theme. For each theme, record how often it happened, when it was first and last seen, which commits it spans, whether a fix held, and the fix that worked. Keep the result in `.sessions/_backlog/install-failure-themes.md`, updating the themes already there rather than starting a new list, so the history stays in one file.
4. **Tell the person.** Report this failure, the theme it belongs to (or that it is new), and the fix that has worked before. When a theme keeps coming back after its fix, say so and propose fixing the installer or server code itself, because another manual workaround will only add another entry.

## Clean

Remove files written by the previous install for this IDE path. Slash **`/clean`** runs `python scripts/clean.py`, the repository's own script, which makes the Installer for the folder it cleans and prints that folder and each file removed (``@agent_tool`` without MCP).

## Diagnose Install

Compare this install with the last entry in `diagnostics.json` on the install path. Report green, yellow, or red, each channel as previous -> current (delta), every new or deleted item, whether the cdd server is running, and which hook events and handler operations are registered on the install path.

Diagnosing is the last step of every install run: the run's *InstallDiagnosis*, what it deployed against the last install, is appended as one install section to `diagnostics.json` (`InstallDiagnostics.record`), and a red one is printed. `diagnose_install` reports the same diagnosis again.

- Green: surface change is at most 10%.
- Yellow: surface change is at most 50%.
- Red: majority of the surface changed. The result starts with `!`, shows each channel delta, and these instructions.

When the result is red, do not treat the last install as wrong until you look:

1. Read the last install in `diagnostics.json` for the channel whose delta is largest.
2. Compare its `items` with the install tree: `skills/**/SKILL.md`, `commands/` or `prompts/`, `rules/**/*.mdc`, `hook-handlers.json`, and the MCP operations recorded for this install.
3. Check whether this install replaced a prior publish or kept it.
4. Check whether a toolset that should deploy was skipped, or an examples toolset was collected.
5. The next install appends another section — do not rewrite the trail.

Guidance instruction and action probes live on `/guidance-diagnostics`, not on install.

## Agent tools diagnostics

Probe **space**, **harness**, and **tools**: ping on the live MCP host; light + heavy invoke in a child process ([`cdd-diagnostic`](https://github.com/abd-works/cdd-diagnostic) fixtures). Results in `diagnostics.json` → `agent_tools`. Slash **`/agent-tools-diagnostics`** → MCP `agent-tools-diagnostics.agent_tools_diagnostics`.

## Ensure Runtimes

Start the MCP host; fail if it stays down. The install starts no hook server: the hook command starts the checkout's hook daemon on the first event.
