"""CommitHistory: the port to git that orders commits and says what a later commit changed."""
from __future__ import annotations

import functools
from abc import ABC, abstractmethod
from pathlib import Path

from harness.git.checkout import Checkout
from harness.git.git import Git, RepoConnectError


class CommitHistoryUnreadable(Exception):
    """Git could not answer what it was asked of a checkout's commits, such as for a commit it does not hold."""


class CommitHistory(ABC):
    """The commits of a checkout, oldest first, as far as its head."""

    @abstractmethod
    def head(self) -> str:
        """The commit the checkout stands on; CommitHistoryUnreadable when it stands on none."""

    @abstractmethod
    def order(self) -> list[str]:
        """Every commit as far as the head, oldest first; none in a folder git keeps no commits for."""

    @abstractmethod
    def changed_after(self, commit: str, files: list[str]) -> str | None:
        """The first commit after commit, as far as the head, that changed one of files; none when none did."""


class GitCommitHistory(CommitHistory):
    """The commits of the checkout holding folder, read with git, each named by its full hash: git makes a short hash
    longer as a repository grows, so a fact kept under one would one day name no commit. What git answers as far as one
    head never changes, so it is kept until the head moves, and a graph refreshed many times on one commit asks git
    once. The head itself is read from git's own files, which starts no git."""

    def __init__(self, folder: Path | str) -> None:
        self._folder = Path(folder)
        self._checkout = Checkout.holding(folder)

    def head(self) -> str:
        commit = self._checkout.commit
        if not commit:
            raise CommitHistoryUnreadable(f"{self._folder} stands on no commit")
        return commit

    def order(self) -> list[str]:
        commit = self._checkout.commit
        return list(_commits_up_to(self._folder, commit)) if commit else []

    def changed_after(self, commit: str, files: list[str]) -> str | None:
        return _first_to_change(self._folder, commit, self.head(), tuple(files)) if files else None


@functools.lru_cache(maxsize=4)
def _commits_up_to(folder: Path, head: str) -> tuple[str, ...]:
    """Every commit as far as head, oldest first."""
    return _asked(folder, "log", "--reverse", "--format=%H", head)


@functools.lru_cache(maxsize=256)
def _first_to_change(folder: Path, commit: str, head: str, files: tuple[str, ...]) -> str | None:
    """The first commit after commit, as far as head, that changed one of files, each named from folder."""
    return next(iter(_asked(folder, "log", "--reverse", "--format=%H", f"{commit}..{head}", "--", *files)), None)


def _asked(folder: Path, *args: str) -> tuple[str, ...]:
    """The lines git answers args with in folder."""
    try:
        return tuple(Git(folder).run(*args).splitlines())
    except RepoConnectError as error:
        raise CommitHistoryUnreadable(str(error)) from error
