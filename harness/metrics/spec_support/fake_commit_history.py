"""A commit history the specs set by hand: the commits in order, and which files each changed."""
from __future__ import annotations

from harness.metrics.commit_history import CommitHistory


class FakeCommitHistory(CommitHistory):
    """Commits c1, c2, ... as the spec lists them, the last the head, with the files each changed. It counts how often
    its commits are asked for (times_asked)."""

    def __init__(self, *commits: str, changes: dict[str, list[str]] | None = None) -> None:
        self._commits = list(commits)
        self._changes = changes or {}
        self.times_asked = 0

    def head(self) -> str:
        return self._commits[-1]

    def order(self) -> list[str]:
        self.times_asked += 1
        return list(self._commits)

    def changed_after(self, commit: str, files: list[str]) -> str | None:
        later = self._commits[self._commits.index(commit) + 1:]
        return next((each for each in later if set(self._changes.get(each, [])) & set(files)), None)

    def committed(self, commit: str, files: list[str] | None = None) -> None:
        """Move the head to a new commit that changed files."""
        self._commits.append(commit)
        self._changes[commit] = files or []
