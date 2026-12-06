# Install leaves a stale copy of the release command

After repinning the stable lane to 989ff0ba5 and reinstalling, the pinned runtime holds the new release steps (analyse changes since the last release, then harden every Hardening ticket on the prompt queue), but `.claude/commands/harness/release/release.md` was not rewritten and still shows the old steps. Find why the installer skips that file (it may no longer write commands there), and either rewrite it on install or remove the stale copy so /release shows what the runtime holds.
