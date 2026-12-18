"""The folder a tier's run works in: a detached git worktree of the checkout at the commit the run records, removed
when the run ends with the hook daemon the tier's specs started in it, and the folder a run before left removed first."""
from __future__ import annotations

import contextlib
import os
import shutil
import stat
import sys
import time
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterator

from harness.e2e_review.e2e_review import ScheduledReview
from harness.git.git import Git
from harness.installation.web_packages import GeneratedWebPackages
from harness.hooks.hook_daemon import HookDaemon

if TYPE_CHECKING:
    from harness.release.test_runs import TestRun, TestRunRecord

# Under the record's folder, the detached worktree each tier's run works in.
WORKTREES_FOLDER = "test-run-worktrees"
# How long git may take to check a commit's files out into a run's worktree, or to remove it.
WORKTREE_SECONDS = 600
# The packages npm installed beside a package.json, which git does not keep and a run's worktree borrows.
INSTALLED_PACKAGES = "node_modules"
# The language adapters an install writes into the checkout, which git does not keep and a run's worktree copies.
INSTALLED_ADAPTERS = Path(".claude") / "language-adapters"
# How long the removal of a run's worktree tries again while a process holds a file in it: a stopped hook daemon's
# start launcher lets go of the daemon's log a moment after the daemon ends. A file held longer leaves the folder for a
# later run to remove, and the tier works in a folder beside it.
HELD_SECONDS = 5
HELD_POLL_SECONDS = 0.1

# What the scheduled e2e run captures in its worktree, brought back to the checkout where its screens are reviewed.
CAPTURED_BY_RUN = Path(".sessions") / ScheduledReview.RELEASE


class _WorktreeFolder:
    """One folder a run's worktree is made in, or one a run before left. A tier's specs start the hook daemon of the
    checkout they run in, which starts outside the run's job, so it runs on past the run and holds its log in the
    folder: it is stopped before the folder is removed."""

    def __init__(self, path: Path, git: Git, hook_daemon: Callable[[Path], HookDaemon], wait: Callable[[float], None]) -> None:
        self.path = path
        self._git = git
        self._hook_daemon = hook_daemon
        self._wait = wait

    def remove(self) -> None:
        """Stop the folder's hook daemon and remove the folder, trying again for a moment while a process lets go of a
        file in it. Raises the last try's OSError when a file is still held, git then forgetting the folder."""
        if not self.path.exists():
            return
        self._hook_daemon(self.path).stop("its test run ended")
        deadline = time.monotonic() + HELD_SECONDS
        while True:
            try:
                return self._removed_once()
            except OSError:
                if time.monotonic() >= deadline:
                    self._forgotten()
                    raise
                self._wait(HELD_POLL_SECONDS)

    def _removed_once(self) -> None:
        if not self.path.exists():
            return
        self._return_installed_packages()
        if not self._git.succeeds("worktree", "remove", "--force", str(self.path)):
            shutil.rmtree(self._reachable_beyond_path_limit(), onexc=self._removed_once_writable)

    def _forgotten(self) -> None:
        """git forgets a worktree whose .git link is gone, so a folder still held holds no checkout git lists."""
        with contextlib.suppress(OSError):
            (self.path / ".git").unlink()

    def _return_installed_packages(self) -> None:
        """Take every link to the checkout's installed packages away, so removing the worktree removes none of them."""
        for folder, names, _ in os.walk(self.path):
            if INSTALLED_PACKAGES not in names:
                continue
            names.remove(INSTALLED_PACKAGES)
            borrowed = Path(folder) / INSTALLED_PACKAGES
            if borrowed.is_symlink() or borrowed.is_junction():
                os.rmdir(borrowed) if sys.platform == "win32" else borrowed.unlink()

    def _reachable_beyond_path_limit(self) -> Path:
        """The folder as Windows opens paths past 260 characters, which git checks out under core.longpaths and
        Windows otherwise refuses to remove."""
        if sys.platform != "win32" or str(self.path).startswith("\\\\?\\"):
            return self.path
        return Path("\\\\?\\" + str(self.path.resolve()))

    def _removed_once_writable(self, remove: Callable[[str], None], path: str, error: BaseException) -> None:
        """Remove path again once it is writable: the install marks the folders of its language adapters read-only,
        and a copy keeps that, which Windows refuses to remove. A failure for another reason is raised as it was."""
        if not isinstance(error, PermissionError):
            raise error
        os.chmod(path, stat.S_IWRITE)
        remove(path)


class RunWorktree:
    """The folder a run's tier works in: a detached git worktree of the checkout, holding the files of the commit the
    run records. The checkout's own folder goes on changing while a tier runs, so a tier run there tests whatever
    commit the folder has reached, under the name of the one it started on."""

    def __init__(self, record: TestRunRecord, run: TestRun, git: Git | None = None,
                 hook_daemon: Callable[[Path], HookDaemon] = HookDaemon, say: Callable[[str], None] = partial(print, flush=True),
                 wait: Callable[[float], None] = time.sleep) -> None:
        self._checkout = record.checkout
        self._commit = run.commit
        self._git = git or Git(self._checkout)
        self._hook_daemon = hook_daemon
        self._say = say
        self._wait = wait
        self._tier_folder = record.folder / WORKTREES_FOLDER / run.tier.value
        # Where the tier works while a file in its own folder is still held.
        self._beside = self._tier_folder.with_name(f"{run.tier.value}-{run.folder_name}")
        self._made = self._at(self._tier_folder)

    @property
    def folder(self) -> Path:
        return self._made.path

    @contextlib.contextmanager
    def made(self) -> Iterator[Path]:
        """The worktree's folder while the tier runs, its hook daemon stopped and the folder removed after. What runs
        before left is removed first; while a process still holds a file in the tier's own folder, the tier works in a
        folder beside it, and a later run removes the held one."""
        self._made = self._at(self._cleared_folder())
        self.folder.parent.mkdir(parents=True, exist_ok=True)
        self._git.run("worktree", "add", "--detach", str(self.folder), self._commit, timeout=WORKTREE_SECONDS)
        try:
            self._borrow_installed_packages()
            self._copy_installed_adapters()
            yield self.folder
        finally:
            self._bring_back_captures()
            self._removed(self._made)
            self._git.succeeds("worktree", "prune")

    def _cleared_folder(self) -> Path:
        """The tier's own folder once what runs before left is removed; the folder beside it while a file there is held."""
        held = [left.path for left in self._left_behind() if not self._removed(left)]
        self._git.succeeds("worktree", "prune")
        if self._tier_folder not in held:
            return self._tier_folder
        self._say(f"this run works in {self._beside} instead")
        return self._beside

    def _left_behind(self) -> list[_WorktreeFolder]:
        """The tier's own folder and each folder beside it a run worked in while the tier's own was held."""
        beside = sorted(self._tier_folder.parent.glob(f"{self._tier_folder.name}-*"))
        return [self._at(path) for path in (self._tier_folder, *beside)]

    def _removed(self, folder: _WorktreeFolder) -> bool:
        """Whether folder is gone; one a process still holds a file in is left, saying so, for a later run to remove."""
        try:
            folder.remove()
            return True
        except OSError as held:
            self._say(f"could not remove {folder.path}, which a run's tier left: {held}; a later run removes it once nothing holds it")
            return False

    def _at(self, path: Path) -> _WorktreeFolder:
        return _WorktreeFolder(path, self._git, self._hook_daemon, self._wait)

    def _borrow_installed_packages(self) -> None:
        """Link each package.json's installed packages from the checkout, since git keeps none and a tier needs them."""
        for package in self._git.run("ls-files", "--", "*package.json").splitlines():
            installed = self._checkout / Path(package).parent / INSTALLED_PACKAGES
            borrowed = self.folder / Path(package).parent / INSTALLED_PACKAGES
            if Path(package).name == "package.json" and installed.is_dir() and borrowed.parent.is_dir():
                self._link(installed, borrowed)

    def _copy_installed_adapters(self) -> None:
        """Copy the language adapters the checkout's install wrote, with the generated folder of each practice's web
        package, which every app's page imports and git does not keep. They are copied, not linked: nothing then needs giving back before the worktree is removed, and a tier
        that writes among them, or a removal that goes wrong, cannot reach the person's own installed folder."""
        installed = self._checkout / INSTALLED_ADAPTERS
        if installed.is_dir():
            shutil.copytree(installed, self.folder / INSTALLED_ADAPTERS)
        GeneratedWebPackages(self._checkout).copy_into(self.folder)

    def _link(self, installed: Path, borrowed: Path) -> None:
        if sys.platform == "win32":
            import _winapi

            _winapi.CreateJunction(str(installed), str(borrowed))
        else:
            os.symlink(installed, borrowed, target_is_directory=True)

    def _bring_back_captures(self) -> None:
        captured = self.folder / CAPTURED_BY_RUN
        if captured.is_dir():
            shutil.copytree(captured, self._checkout / CAPTURED_BY_RUN, dirs_exist_ok=True)
