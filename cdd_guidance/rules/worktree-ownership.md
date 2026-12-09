---
description: "Treat the complete worktree as the unit committed and pushed"
alwaysApply: true
---

# Worktree Ownership

The Git worktree is the unit of isolation. Every modified, staged, deleted, and untracked file in that worktree belongs to it, whether the change came from the user, an agent, a generator, or a tool.

When the user says to commit or push the repository, commit and push the entire worktree. Do not filter files by task scope, session paths, who changed them, or which changes you recognize. Inspect the complete status and diff, then stage all changes with `git add -A` and commit them together. Only leave something out when the user explicitly excludes it; never silently narrow the request.

Finishing a work session follows the same rule. Commit the repository root before pushing the session branch and merging it to main. Worktrees already provide the required isolation, so additional path filtering can strand valid work in a branch that the user asked to finish.

## When another chat shares the checkout

When the user has not said to commit everything and another chat or robot works in the same checkout, the index and the uncommitted files are shared, so protect what is not yours:

- Commit with `git commit --only <your paths> -m "..."`. `git add` then `git commit` commits the whole index, including files the other chat staged. Check `git diff --cached --stat` first, and re-read a shared file just before editing it, since the other chat may have rewritten it.
- Never run `git reset --hard`, `git checkout -- .` or `git stash` there: each wipes or hides the other chat's uncommitted work. Try a merge or cherry-pick in a scratch worktree (`git worktree add --detach <scratch> HEAD`) instead.
- Before removing a worktree, copy the files git ignores under its `.sessions/` (session.json, session.log, logs, validation reports) into the same place in the main checkout, because removing the worktree deletes them for good.
