# vale-02: a plain install takes the IDE of the last install into another project, so a Claude checkout gets a new .cursor tree

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d` (holds 5451e1e9e).
- **Story:** register-and-install-toolsets / Choose Where To Install. No scenario covers the IDE a plain install picks after an install into another project.
- **Module and class:** `harness/installation/installer.py` `Installer.create` (`layout = IdeLayout(ide or last_ide or ...)`), `harness/installation/install_target.py` `InstallTarget.from_last_install`.
- **Severity:** wrong result.

## Steps

Sandbox env as in vale-01 (`CDD_HOME`, `HOME`, `USERPROFILE`, `APPDATA` in `C:\dev\_et\release-2\vale`, `CDD_SERVER_PORT=9051`).

1. From the clone `work/cdd`: `python scripts/install.py --ide Claude`. The checkout is installed into `work/cdd/.claude`.
2. `python scripts/install.py --from-chat C:\dev\_et\release-2\vale\work\other-project` (no `--ide`; it defaults to Cursor). `.install-state.json` beside the installer now says `{"ide": "Cursor", "path": "...\\other-project\\.cursor"}`.
3. `python scripts/install.py` (a plain install, as `/install` runs it).

## Expected

5451e1e9e says a plain install goes to "the checkout's own IDE folder" when the last install went into another project. The checkout's own folder is `.claude`, the IDE it was last installed for; the other project's IDE says nothing about the checkout.

## Actual

The plain install wrote a whole new `work/cdd/.cursor` tree (and `~/.cursor/mcp.json` in the sandbox home), and `.install-state.json` now names `work\cdd\.cursor`. `.claude` was left behind with the last install's commands, so it goes stale from here on, and every later plain install keeps going to `.cursor`. Install output: `runtime language adapters: copied to ...\cdd_home\runtime\.cursor\language-adapters`. The fix drops the other project's folder but keeps its IDE.

## Tier that should catch it

Unit: `install_target_spec.py` / `installer_spec.py`. The 5451e1e9e examples pass the IDE in by hand (`IdeLayout("Claude")` with a Claude folder), so they never meet a last install whose IDE differs from the checkout's own.
