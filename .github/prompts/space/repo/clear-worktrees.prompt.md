---
description: 'Clear away the worktrees of this repository whose work is done, and what they left behind: remove each worktree whose branch is merged into main, its branch kept; delete each folder beside the main…'
---

Clear away the worktrees of this repository whose work is done, and what they left behind: remove each
worktree whose branch is merged into main, its branch kept; delete each folder beside the main clone named as its
worktrees are that is no longer a worktree; and delete git's record of each worktree whose folder is gone,
clearing read-only flags and taking the folder over when Windows refuses. Keep the main clone, the worktree of
the project the call names, every worktree whose branch has commits not on main, even when its session is closed,
and every worktree holding work not committed. Answer what was removed and what was kept, each with why: tell the
person the report.

Use MCP tool: `repo.clear_worktrees()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
