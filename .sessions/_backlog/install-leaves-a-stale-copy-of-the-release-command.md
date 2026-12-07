# Install leaves a stale copy of the release command

Cause found 2026-12-05: a plain `python scripts/install.py` run in this repository installs into the saved install path, and that path was `C:\dev\paradise-mobile\pml-web\.claude`, left by an earlier install into pml-web. So every plain install after 14:50 wrote skills, commands and diagnostics into pml-web, and this repository's `.claude/commands/harness/release/release.md` kept the old release steps. Fixed for now by installing with `--ide Claude --path C:\dev\abd-context-driven-delivery\.claude`, which put the saved path back here.

Still to fix: a plain install run from a CDD checkout should install into that checkout's own `.claude` (or say plainly which folder it is writing to), so an install made for another project never sends this repository's installs there.
