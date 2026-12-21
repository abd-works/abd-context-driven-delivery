"""WorkingCopyFiles - the files of the working copies the cdd server reads, listed once for each and kept until a write
or a refresh says files changed, so a page that lists every fidelity's files never walks the repository on a server
thread (#131)."""

from __future__ import annotations

import os
import posixpath
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from harness.git.checkout import Checkout
from harness.git.git import Git
from harness.git.git_facts import GitFolder
from harness.graph.file_lines import walk
from harness.installation.web_packages import GENERATED_FOLDER, WEB_PACKAGE


# Installed packages and caches hold no one's work. Hidden folders hold tools and caches too, but a module's .context
# folder holds its models and maps, so a search looks inside it and a person can choose it as a practice root.
UNWORKED_FOLDERS = frozenset({"node_modules", "__pycache__"})
WORKED_HIDDEN_FOLDERS = frozenset({".context"})


def holds_work(folder_name: str) -> bool:
    """Whether a folder of this name can hold someone's work: not installed packages or a cache, and not hidden unless
    it is one of the hidden folders that do, such as .context."""
    return folder_name not in UNWORKED_FOLDERS and (not folder_name.startswith(".") or folder_name in WORKED_HIDDEN_FOLDERS)


class WorkingCopyFiles:
    """The files under the folders a session searches. In a git working copy they are the files git tracks or would
    track (``git ls-files --cached --others --exclude-standard``), asked once at the working copy's top for every folder
    under it, so what .gitignore leaves out, such as a build, is never read, with the files of every web package's
    generated folder, which git ignores but a person reviews beside the Python they come from; a folder in no working
    copy is walked. Each listing is kept until ``changed`` is called, after a write, a delete, or an edit, or until it is
    LISTING_KEPT_SECONDS old, for a file a tool made that told no one."""

    def __init__(self) -> None:
        # Each listing kept, by what it lists (the working copy's own files at its top, or the files holding work under a
        # folder), with when it was made and the paths from that folder it holds.
        self._held: dict[tuple[str, Path], tuple[float, list[str]]] = {}
        # Each searched folder's own real path and the top of the working copy it lies in, none for a folder in none.
        self._tops: dict[Path, tuple[Path, Path | None]] = {}

    def work_under(self, folder: Path | str) -> list[str]:
        """The files under folder that hold someone's work, each a path from folder with forward slashes: in a working
        copy what git lists under it, or, in none, what a walk finds; either way none inside installed packages or a
        hidden folder (``holds_work``)."""
        named = Path(os.path.abspath(folder))
        if self._working_copy(named)[1] is None:
            return self._kept(("walked", named), lambda: self._walked(named))
        return self._kept(("work", named), lambda: [path for path in self.tracked_under(named) if all(map(holds_work, path.split("/")[:-1]))])

    def tracked_under(self, folder: Path | str) -> list[str]:
        """Every file git tracks or would track under folder, a folder in a working copy, and that is on the disk, each a
        path from folder with forward slashes, hidden folders and all, from the one listing of its working copy."""
        real, top = self._working_copy(Path(os.path.abspath(folder)))
        if top is None:
            return []
        listed = self._kept(("tracked", top), lambda: self._ask_git(top))
        if real == top:
            return listed
        inside = real.relative_to(top).as_posix() + "/"
        # Kept as the whole listing is, so a caller sees the same list until files change.
        return self._kept(("tracked", real), lambda: [path[len(inside):] for path in listed if path.startswith(inside)])

    def changed(self) -> None:
        """List every folder again on its next search: files were written, deleted, or edited."""
        self._held.clear()
        self._tops.clear()

    def _kept(self, kept_as: tuple[str, Path], listing: Callable[[], list[str]]) -> list[str]:
        held = self._held.get(kept_as)
        if held is not None and time.monotonic() - held[0] < LISTING_KEPT_SECONDS:
            return held[1]
        files = listing()
        self._held[kept_as] = (time.monotonic(), files)
        return files

    def _working_copy(self, folder: Path) -> tuple[Path, Path | None]:
        """folder's real path and the top of the checkout holding it, as *Checkout* finds it, when git works there: its
        git folder, or the one a linked worktree's .git file names, holds a HEAD. None for a folder in no clone, such as
        a project whose empty .git folder only marks its root, or a worktree whose git folder is gone. Found once for each
        folder until files change."""
        if folder not in self._tops:
            top = Checkout.holding(folder).folder
            own = GitFolder(top).own_folder()
            self._tops[folder] = (folder.resolve(), top if own is not None and (own / "HEAD").is_file() else None)
        return self._tops[folder]

    def _ask_git(self, top: Path) -> list[str]:
        """Every file git tracks or would track in the working copy at top, but a tracked file deleted from the disk: git
        says which those are, so no file listed is looked for on the disk."""
        git = Git(top)
        # Each look walks the working copy, a third of a second on some 8,000 files, so git makes the two at once.
        with ThreadPoolExecutor(max_workers=1) as beside:
            deleted = beside.submit(git.listed, "ls-files", "--deleted")
            listed = git.listed("ls-files", "--cached", "--others", "--exclude-standard")
            gone = set(deleted.result())
        return [path for path in dict.fromkeys([*listed, *self._generated_beside(top, listed)]) if path not in gone]

    def _generated_beside(self, top: Path, listed: list[str]) -> list[str]:
        """Every file of the generated folder of the web package beside each package git lists a file of, in the working
        copy at top: the TypeScript the install generates from the Python, which git ignores but every listing and the
        knowledge graph show. Looked for only beside the folders git lists, so no walk of the working copy."""
        packages = {posixpath.dirname(path) for path in listed}
        found = []
        for package in sorted(packages):
            generated = top / package / WEB_PACKAGE / GENERATED_FOLDER
            if generated.is_dir():
                inside = posixpath.join(package, WEB_PACKAGE, GENERATED_FOLDER) if package else posixpath.join(WEB_PACKAGE, GENERATED_FOLDER)
                found += [f"{inside}/{name}" for name in self._walked(generated)]
        return found

    def _walked(self, folder: Path) -> list[str]:
        """Every file under folder that holds someone's work, its folders walked and those that hold none skipped; plain
        strings, since building a Path for every file of a large folder made the search take a second."""
        files = []
        base = str(folder)
        for found, folders, names in walk(base):
            folders[:] = [name for name in folders if holds_work(name)]
            inside = found[len(base):].strip("\\/").replace("\\", "/")
            files += [f"{inside}/{name}" if inside else name for name in names]
        return files


# How long a listing is kept when nothing says files changed: a file an agent's own tool made, which tells the server
# nothing, shows within this long, while the many fidelities a page lists at once all read one listing.
LISTING_KEPT_SECONDS = 30.0

# The one listing the cdd server's sessions share: every file manager of every session reads through it, so a write in
# one tells every other that files changed.
WORKING_COPY_FILES = WorkingCopyFiles()
