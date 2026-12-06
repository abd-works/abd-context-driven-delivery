# vale-01: /install run in another project installs into the CDD checkout, never into that project

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d` (holds the installer fix 5451e1e9e).
- **Story:** register-and-install-toolsets / Choose Where To Install. No scenario covers `/install` typed in a chat of another project.
- **Module and class:** `harness/installation/installer.py` `Installer.install` (the `@command(name="install")` text, which publishes `install.py` with no `--from-chat` or `--path`), `harness/installation/install_target.py` `InstallTarget.from_last_install`.
- **Severity:** wrong result.

## Steps

Sandbox env: `CDD_HOME`, `HOME`, `USERPROFILE`, `APPDATA` in `C:\dev\_et\release-2\vale`, `CDD_SERVER_PORT=9051`, `PYTHONUTF8=1`.

1. `work/cdd` is a clone of the build; `work/other-project` is a git repo with its own `.claude/settings.json`.
2. From `work/cdd`: `python scripts/install.py --from-chat C:\dev\_et\release-2\vale\work\other-project --ide Claude` (as the chat bar's Run install does). `other-project/.claude` gets CDD, and `harness/installation/.install-state.json` names `other-project\.claude`.
3. Read `other-project/.claude/commands/harness/installation/install.md`: it tells the agent to run, from the repository root, `<python> "C:\dev\_et\release-2\vale\work\cdd\scripts\install.py"` with no arguments.
4. Run exactly that from `work/other-project` (what `/install` in that project's chat does).

## Expected

`/install` in a chat of other-project refreshes other-project's `.claude`, the project the chat works in and the one the command was installed into. The Installer's module context says an install that names no folder goes to the last install's folder, and the chat bar passes `--from-chat` for the same purpose.

## Actual

The install wrote `work/cdd/.claude` (its `diagnostics.json` was rewritten at 21:20:38) and left `other-project/.claude` as it was (21:20:33). `.install-state.json` moved back to `work\cdd\.claude`. Since 5451e1e9e a last install outside the checkout is never used, and the published command names no folder, so `/install` (and `/clean` the same way) in any other project can only reach the CDD checkout. The person sees exit 0 and believes their project was refreshed.

## Tier that should catch it

Unit (`scripts/install_spec.py` or the installer's command text spec): the command published into a project other than the checkout should carry `--from-chat <that project>` or `--path <its IDE folder>`. Nothing checks the command text an install writes into another project; the 5451e1e9e fix was tested only from the checkout's side.
