"""One commit of a checkout, built for a lane into a folder of its own, and checked before the lane serves it."""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Callable

from harness.git.folder_deletion import FolderDeletion
from harness.git.git import Git, RepoConnectError
from harness.installation.toolset_import_check import ToolsetImportCheck, ToolsetsDoNotImport
from harness.process.process import PythonInterpreter

# Each pinned commit is built into a folder of its own, runtime-<commit>, so a pin never writes over the code a server runs.
BUILD_PREFIX = "runtime-"
# How much of the commit names its build: enough to tell commits apart, short enough to keep Windows paths in bounds.
BUILD_COMMIT_CHARS = 12
# The folder a build is written into until every toolset in it imports.
_BUILDING_SUFFIX = ".building"


class PinFailed(Exception):
    """git could not copy the checkout's commit into its build."""

    def __init__(self, checkout: Path, detail: str) -> None:
        super().__init__(f"could not pin the cdd runtime to {checkout}: {detail}")
        self.checkout = checkout


class BuildNotChecked(Exception):
    """A lane was asked to serve a build whose toolsets were never checked to import."""

    def __init__(self, folder: Path) -> None:
        super().__init__(f"{folder} was not served: its toolsets were not checked to import; check the build first")
        self.folder = folder


def edited_in(diff: str) -> list[str]:
    """The paths ``git diff --name-only -z`` names, each ended by a NUL, so a path with spaces is read whole."""
    return [path for path in diff.split("\0") if path]


def _blobs_listed(listed: str) -> dict[str, str]:
    """The blob of each path ``git ls-tree -z`` lists (``<mode> <type> <blob>``, a tab, then the path, each entry ended
    by a NUL), by path; a path the commit does not hold is not listed."""
    entries = [entry.split("\t", 1) for entry in listed.split("\0") if "\t" in entry]
    return {path: header.split()[2] for header, path in entries}


class KeptEdits:
    """The markdown files the person edited in the build a lane served, sorted for the build of a new commit: kept, when
    the new commit holds the file as the served build's commit shipped it, so the edit is copied over; a clash, when the
    new commit changed it too, so the build holds the commit's version and the person's edit stays in the served build;
    and left out, when the new commit no longer holds it. Each file is told apart by the blob each commit holds for it."""

    def __init__(self, kept: list[str], clashes: list[str], served: Path) -> None:
        self.kept = kept
        self.clashes = clashes
        self._served = served

    @classmethod
    def from_blobs(cls, edited: list[str], shipped_before: dict[str, str], shipped_now: dict[str, str], served: Path) -> KeptEdits:
        """Sort edited, the paths the person changed in served, by the blob the served build's commit (shipped_before)
        and the new commit (shipped_now) each hold for them."""
        held = [path for path in edited if path in shipped_now]
        kept = [path for path in held if shipped_now[path] == shipped_before.get(path)]
        return cls(kept, [path for path in held if path not in kept], served)

    @classmethod
    def from_git(cls, diff: str, listed_before: str, listed_now: str, served: Path) -> KeptEdits:
        """Sort the files git's diff of served names (``diff --name-only -z``) by the blobs ``ls-tree -z`` lists for
        them in the served build's commit (listed_before) and the new commit (listed_now)."""
        return cls.from_blobs(edited_in(diff), _blobs_listed(listed_before), _blobs_listed(listed_now), served)

    def copy_into(self, build: Path) -> None:
        """Copy each kept file from the build served before into build, over the version the commit ships."""
        for path in self.kept:
            shutil.copyfile(self._served / path, build / path)

    @property
    def clash_report(self) -> str:
        """What an install prints for the clashes: each file the new commit also changed, that the build holds the
        commit's version, and where the person's edit still is; empty when nothing clashed."""
        if not self.clashes:
            return ""
        return (f"the new commit also changed {', '.join(self.clashes)}, so the build holds the commit's version, not "
                f"the edit made in the build served before; that edit is still in {self._served}")


class RuntimeBuild:
    """The current commit of one checkout, built for a lane into ``runtime-<commit>`` in the lane's home, never from the
    checkout's uncommitted files. ``check`` writes the commit there and imports every toolset the server enrols in a
    separate Python; a build whose toolsets do not all import is removed and refused with *ToolsetsDoNotImport*, so only
    a checked build exists to serve."""

    def __init__(self, lane_folder: Path, checkout: Path, interpreter: PythonInterpreter) -> None:
        self.checkout = checkout.resolve()
        self._checkout_git = Git(self.checkout)
        self._interpreter = interpreter
        self.commit = self._git(self._checkout_git, "rev-parse", "HEAD")
        self.folder = lane_folder / f"{BUILD_PREFIX}{self.commit[:BUILD_COMMIT_CHARS]}"

    def __str__(self) -> str:
        """The commit, and the uncommitted changes to the checkout's code the build leaves out."""
        left_out = self.left_out
        short = self.commit[:BUILD_COMMIT_CHARS]
        return f"{short}; left out the uncommitted changes to {', '.join(left_out)}" if left_out else short

    @property
    def is_checked(self) -> bool:
        """True once the build holds its commit and every toolset there imported; only then does its folder exist."""
        return self.folder.is_dir()

    @property
    def left_out(self) -> list[str]:
        """The checkout's Python files with changes no commit holds, which the build serves without."""
        changed = self._git(self._checkout_git, "status", "--porcelain", "--untracked-files=all")
        paths = [line[3:].strip('"') for line in changed.splitlines()]
        return [path for path in paths if path.endswith(".py")]

    def check(self) -> None:
        """Write the commit into a building folder, import every toolset there, and keep it as the build only when all
        of them import; otherwise remove it and refuse with *ToolsetsDoNotImport*. A build already checked is kept."""
        if self.is_checked:
            return
        building = self.folder.with_name(self.folder.name + _BUILDING_SUFFIX)
        self._write_commit_into(building)
        try:
            ToolsetImportCheck(self._interpreter, building).require()
        except ToolsetsDoNotImport:
            FolderDeletion(building).delete()
            raise
        building.rename(self.folder)

    def keep_edits_from(self, served: Path) -> KeptEdits:
        """Copy into this build the markdown files the person edited in served, the build the lane serves, such as the
        global robot instructions kept in the .cdd folder of the CDD it serves, so a pin keeps them, and answer what was kept and what
        clashed. Only markdown is kept, since code must be the commit's. A file is copied only when this build's commit
        holds it as the served build's commit shipped it; one this commit changed too keeps the commit's version and is
        a clash, so the person's edit never writes over the commit's change unseen. A served folder that is this build,
        or no build, keeps nothing."""
        if served.resolve() == self.folder.resolve() or not (served / ".git").exists():
            return KeptEdits.from_blobs([], {}, {}, served)
        diff = self._git(Git(served), "diff", "--name-only", "-z", "--", "*.md")
        edited = edited_in(diff)
        edits = KeptEdits.from_git(diff, self._listed(Git(served), edited), self._listed(Git(self.folder), edited), served)
        edits.copy_into(self.folder)
        return edits

    def _listed(self, git: Git, paths: list[str]) -> str:
        """What ``ls-tree -z`` lists of paths in the commit git's folder holds; nothing for no paths."""
        return self._git(git, "ls-tree", "-z", "HEAD", "--", *paths) if paths else ""

    def require_checked(self) -> None:
        """Refuse a build whose toolsets were never checked, before a lane serves it."""
        if not self.is_checked:
            raise BuildNotChecked(self.folder)

    def _write_commit_into(self, building: Path) -> None:
        FolderDeletion(building).delete()
        built = Git(building)
        self._git(self._checkout_git, "init", "--quiet", str(building))
        self._git(built, "config", "core.longpaths", "true")
        self._git(built, "fetch", "--quiet", "--no-tags", str(self.checkout), self.commit)
        self._git(built, "checkout", "--quiet", "--force", "--detach", "FETCH_HEAD")
        self._mirror_origin(built)

    def _mirror_origin(self, built: Git) -> None:
        """Give the build the checkout's ``origin``: tools that cite the repository, such as the catalog, read it."""
        if not self._checkout_git.succeeds("remote", "get-url", "origin"):
            return
        self._git(built, "remote", "add", "origin", self._git(self._checkout_git, "remote", "get-url", "origin"))

    def _git(self, git: Git, *arguments: str) -> str:
        """Run git for this build; a failure is the pin's failure."""
        try:
            return git.run(*arguments)
        except RepoConnectError as failure:
            raise PinFailed(self.checkout, str(failure)) from failure


class BuildReadying:
    """What readies a checked build before a lane serves it: the one step an install registers
    (``BUILD_READYING.ready_with(step)``, scripts/install.py), which copies the language adapters into the build and
    installs the apps' npm packages there, each moved from the checkout the build was made from, so the first chat to
    open an app on the new code finds it installed. The framework imports no app, so the install that knows them
    registers the step. The process keeps one (``BUILD_READYING``); with no step registered, a build is served as it
    was checked."""

    def __init__(self) -> None:
        self._step: Callable[[RuntimeBuild], None] | None = None

    def ready_with(self, step: Callable[[RuntimeBuild], None] | None) -> Callable[[RuntimeBuild], None] | None:
        """Have step(build) ready each checked build before it is served; none readies nothing. Answers the step it
        replaces, so a caller that registers its own for a while can put that one back."""
        replaced, self._step = self._step, step
        return replaced

    def ready(self, build: RuntimeBuild) -> None:
        """Ready the checked build, when a step is registered."""
        build.require_checked()
        if self._step is not None:
            self._step(build)


BUILD_READYING = BuildReadying()
