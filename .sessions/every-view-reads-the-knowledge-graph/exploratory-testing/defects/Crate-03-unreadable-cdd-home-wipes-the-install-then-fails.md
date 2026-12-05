# Crate-03: A leftover CDD_HOME with an unreadable runtime.json makes an install delete every installed file, then fail, blaming the Diagnose toolset

- **Title** - When `CDD_HOME` names a home whose `runtime.json` cannot be read, `scripts/install.py` first cleans the IDE folder (every skill, command, rule, agent, reference and language adapter is deleted and the record emptied), then stops with a traceback `install failed for cdd_guidance.actions.diagnose.diagnose:Diagnose: RuntimeRecordUnreadable ...`, leaving the project with no CDD install at all.
- **Charter** - 6, Install publishes what changed. Card d9b0de98af19.
- **Tester** - Crate
- **Story** - Register and install toolsets / Install markdown files / Store Install State. No scenario covers an install that fails after its clean; "Know the files of an install that stopped halfway" covers a stop during publish only for the record.
- **Module and class** - `harness/installation/installer.py`, *InstallRun.run* (`installer.clean()` runs before `self.publish()`, and `publish` reads `installer.repository_toolsets()`, which is where the failure is raised); *Installer.repository_toolsets* wraps the home's *RuntimeRecordUnreadable* (`harness/mcp/cdd_home.py`) as a *ToolsetInstallFailed* of the first toolset, `Diagnose`.
- **Severity** - blocks work (a working install is destroyed by a failure that has nothing to do with it)

## Steps

Sandbox `C:\dev\_hardening\every-view\install`, env from its `env.sh` (USERPROFILE, HOME, APPDATA, LOCALAPPDATA into the sandbox, PYTHONUTF8=1).

1. A complete install in `wipetest\.claude` (79 skills; copied from a finished install of 834b670f4 into `empty\.claude`).
2. A leftover home `cdd-home-stale\runtime.json`, hand-written with single backslashes, as a person might write it:
   ```
   {
     "source": "C:\dev\_hardening\every-view\install\gone-checkout",
     "mode": "checkout",
     "python": "C:\dev\abd-context-driven-delivery\.venv\Scripts\python.exe"
   }
   ```
3. `CDD_HOME=...\cdd-home-stale CDD_SERVER_PORT=9605 python scripts/install.py --ide Claude --path ...\wipetest\.claude` from a checkout at 834b670f4.
4. `find wipetest/.claude -type f` - only `.gitignore`, `.install-lock`, `.install-state.json` (with `installed_files: []`), `diagnostics.json`; `skills/` is empty.

## Expected

The install refuses before touching the IDE folder, saying the home's `runtime.json` cannot be read and where (the text of *RuntimeRecordUnreadable* is good: "fix or remove it, then install again"), exit non-zero, and the previous install is left as it was. The module context says a record that cannot be read "stops the install and the clean ... rather than being written over, so no installed file is forgotten"; the same care is expected for the home's record. The failure should not be named after `Diagnose`.

## Actual

Exit 1, a 30-line traceback ending

```
harness.installation.installer.ToolsetInstallFailed: install failed for cdd_guidance.actions.diagnose.diagnose:Diagnose: RuntimeRecordUnreadable: C:\dev\_hardening\every-view\install\cdd-home-stale\runtime.json is not readable JSON (Invalid \escape: line 2 column 16 (char 17)); fix or remove it, then install again
```

and the IDE folder emptied: 79 skills, the commands, rules, agents, references and language adapters gone, and the record saved with no files.

## Tier that should catch it

Unit: an *InstallRun* spec where `repository_toolsets` (or any step of `publish`) raises, expecting the folder's previous files still there. Heavy: an install with an unreadable `runtime.json` in its CDD_HOME. No spec makes the publish fail after the clean.
