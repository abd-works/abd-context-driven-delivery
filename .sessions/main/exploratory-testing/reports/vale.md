# Vale: charter 5, install and release

**Build tested:** a clone of `16e09201d` (main, from `C:\dev\abd-context-driven-delivery-hardening\build-under-test`). The installer fix `5451e1e9e` (saved install path) **is in this build** (`git merge-base --is-ancestor 5451e1e9e 16e09201d` holds), and so is the release-steps change `989ff0ba5`. The build-under-test checkout was only read.

**Sandbox:** `C:\dev\_et\release-2\vale\work` (`cdd` clone, `other-project`, `origin.git` bare with v1.0.0 to v1.2.1), a temporary-folder project at `%TEMP%\vale-tmp-project`, `CDD_HOME`, `HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA` all under `C:\dev\_et\release-2\vale`, `CDD_SERVER_PORT=9051`. Release was never called with publish true; nothing was pushed outside the sandbox's own bare origin. The sandbox cdd server was stopped at the end. Notes, one line per try: `C:\dev\_et\release-2\vale\work\notes.md`.

## What I tested

Install:
- Plain `--ide Claude` install of the clone (1m45s first time, a few seconds after): wrote the clone's `.claude`, saved it as the last install, pinned the sandbox runtime. No write reached the real `~/.claude.json`, `~/.cdd` or `~/.claude`.
- `--from-chat other-project --ide Claude` (the chat bar's Run install): wrote other-project's `.claude` and kept its own `settings.json`.
- A plain install after that went back to the clone's `.claude`. The 5451e1e9e fix holds for the path.
- The `/install` command as published into other-project, run from that project.
- `--from-chat` with no `--ide`, then a plain install.
- An install into a folder in the system's temporary folder: the last install is unchanged, and `.mcp.json` names port 9051 and the project.
- `--pin-runtime` after a commit that changes the release tool's text.
- Upgrading from the commit before release left `harness/diagnostics` (`4c38e072c^`) to main: the old `commands/harness/diagnostics/release.md` was removed, as it should be.

Version and release (through `CddVersion` in process, the toolset the server serves):
- Preview of a version already tagged locally: refused. With no runs, or e2e failed: ReleaseOnRed. Both tiers passed on HEAD: notes answered. A commit after the green runs: refused, with both commits named. A corrupt `test-runs.json`: refused, naming the file. All of these are right.
- A tag that is only on origin, a `v1.3` short tag, `/version` with an older version, `/version` with the same version, and the badge text after `/version`.

## Defects (all assigned to Chisel)

| File | Card | Severity |
|---|---|---|
| vale-01-install-in-other-project-writes-checkout.md | cfbdc7e8a960 | wrong result |
| vale-02-plain-install-takes-other-projects-ide.md | f6e42e74d0c0 | wrong result |
| vale-03-repin-leaves-commands-stale.md | 27ef3f136b13 | wrong result |
| vale-04-install-never-names-its-folder.md | f4c1b6c59444 | misleading message |
| vale-05-release-misses-tag-on-origin.md | d89f65335175 | wrong result |
| vale-06-version-and-release-accept-older-version.md | 5f6c4eb4f857 | wrong result |
| vale-07-unreleased-version-reads-as-latest-release.md | 0cb1de7b695c | misleading message |

The worst are these:
- **vale-01.** Since 5451e1e9e, `/install` typed in any other project refreshes the CDD checkout and never that project, and it ends with exit 0.
- **vale-03.** A repin serves new tool text while `/release` and every other installed command keep the old text. This is the stale `/release` from the theme's evidence, reached by a second route that is still open.
- **vale-05.** A version tagged on origin but not yet fetched passes the preview. A publish would then push HEAD before failing on the tag.

## Seen but not filed

- **The real checkout holds a stale `/release` that no install removes.** `C:\dev\abd-context-driven-delivery\.claude\commands\harness\diagnostics\release.md` and `version.md` date from Nov 24, and `.claude/.install-state.json` does not list them, so no install or `/clean` will ever remove them. In the sandbox the same upgrade removed them correctly, so these are orphans from the saved-path era. Someone should delete them by hand. Chats still list `harness:diagnostics:release` beside `harness:release:release`.
- **A dead tracked file.** `harness/installation/.deploy-state.json` is tracked in git, names `C:\Users\thoma\...\Temp\...`, and nothing reads it (cosmetic).
- **Old stories in the release notes.** They list `cdd-chat-small-fixes` as completed in this release although it was already in `_complete` at v1.2.1; it was reopened and closed again. The notes also hold many `sessions:` housekeeping commits.

## Still at risk

- **`publish=True` itself.** By the charter's rule I never ran it. Its order (push HEAD, tag, push tag, `gh release create`) has no rollback: a failure after the first push leaves a half release.
- **`--from-latest`, `--update` and `--restart-everything`.** I did not run them: they stop app servers and need app ports beyond my two.
- **The dev lane.** I did not run `--dev-lane` or a ticket worktree's pin.
- **Which record /release reads.** Step 3 of `/release` records runs in whichever cdd home the shell's `CDD_HOME` names, and the release reads the server's home. A dev-lane chat may read a different record than the one the runs wrote.
- **The cadence's real tier runs.** I did not run `python -m harness.release.test_runs`; I seeded the record instead.
- **Concurrent installs.** I did not test two installs at once, or an install interrupted halfway.
