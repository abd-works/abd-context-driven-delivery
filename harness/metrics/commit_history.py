"""CommitHistory: the port to git that orders commits and says what a later commit changed."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from harness.git.git import Git


class CommitHistory(ABC):
    """The commits of a checkout, oldest first, as far as its head."""

    @abstractmethod
    def head(self) -> str:
        """The commit the checkout stands on."""

    @abstractmethod
    def order(self) -> list[str]:
        """Every commit as far as the head, oldest first."""

    @abstractmethod
    def changed_after(self, commit: str, files: list[str]) -> str | None:
        """The first commit after commit, as far as the head, that changed one of files; none when none did."""


class GitCommitHistory(CommitHistory):
    """A checkout's commits, read with git, each named by its short hash."""

    def __init__(self, folder: Path | str) -> None:
        self._git = Git(folder)

    def head(self) -> str:
        return self._git.run("rev-parse", "--short", "HEAD")

    def order(self) -> list[str]:
        return self._git.run("log", "--reverse", "--format=%h").splitlines()

    def changed_after(self, commit: str, files: list[str]) -> str | None:
        if not files:
            return None
        later = self._git.run("log", "--reverse", "--format=%h", f"{commit}..HEAD", "--", *files).splitlines()
        return later[0] if later else None
