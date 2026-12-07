# vale-03: a repin serves the new commit's tools while the installed /release and every other command keep the old text

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d`, plus one sandbox commit `d262a3bc1` on the clone's own main.
- **Story:** register-and-install-toolsets / Publish Mods For Every Chat ("Follow the approved lane on a repin..."). No scenario says what a repin does to the IDE folder's commands and skills.
- **Module and class:** `scripts/install.py` `_switch_server_only` (`--pin-runtime`), `harness/mcp` *ServedCheckout* `pin`.
- **Severity:** wrong result (the release steps a chat follows do not match the tool the server runs).

## Steps

Sandbox env as in vale-01.

1. In the clone `work/cdd` on main, install in full: `python scripts/install.py --ide Claude`.
2. Change the release tool's text (step 4 of `CddVersion.release`'s docstring in `harness/release/cdd_version.py`) and commit it on main (`d262a3bc1`).
3. Repin: `python scripts/install.py --pin-runtime`. Output: `cdd server: running (pid 43276, pinned ...\cdd_home\runtime)`, `language adapters: 60 written`, exit 0.
4. `grep -c VALE-MARK .claude/commands/harness/release/release.md cdd_home/runtime/harness/release/cdd_version.py`

## Expected

After a repin, the `/release` command a chat runs carries the same steps as the `cdd-version.release` tool the repinned server answers with. The theme 5 evidence records exactly this ("The `/release` command stayed stale after a repin"), and the person's working habit is to repin rather than run a full install. Either the repin rewrites the commands and skills whose source changed, or it says that they are now stale and that a full install is needed.

## Actual

`.claude/commands/harness/release/release.md`: 0 matches (old steps). `cdd_home/runtime/.../cdd_version.py`: 1 match (new steps). The repin printed nothing about commands, skills or rules, so the person has no sign that `/release` now differs from the tool it calls. The `--pin-runtime` help says "Only pins, skipping the full install", which is the only hint. The backlog item `install-leaves-a-stale-copy-of-the-release-command.md` blamed the saved install path; that cause is fixed by 5451e1e9e, but this second path to the same stale command is open.

## Tier that should catch it

Heavy (`scripts/install_heavy_spec.py`): pin a checkout whose command text changed and compare the installed command with the served tool's description. The heavy specs check the pin moves the server, never what the IDE folder holds afterwards.
