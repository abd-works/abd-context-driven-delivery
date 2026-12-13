"""The temporary folders specs make for themselves, each told to the spec process's reaper, so it is removed once the
process ends, however it ends, as well as when the spec removes it.

Specs that called ``tempfile.mkdtemp`` or ``tempfile.TemporaryDirectory`` themselves left about 70,000 folders in
%TEMP% (card 968f322736bd): a folder an example removes in its ``after`` hook stays when the process is killed first, or
when the spec never removes it, and a run outside ``scripts/test.ps1`` has no run folder that takes them all away. A spec
makes its folders through *SPEC_FOLDERS* instead, which answers just what tempfile answers, so nothing else in the spec
changes; *FoldersMadeAlone* names each spec file that still calls tempfile itself."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Protocol

from space.session.spec_support.folder_reaper import HELD_FOLDERS, SPEC_FOLDER_PREFIX


class FolderHolder(Protocol):
    """What has a folder removed once its process ends: *HeldFolders* in a spec run."""

    def hold(self, folder: Path) -> None: ...


class SpecFolders:
    """Makes a spec's temporary folders as tempfile does, each named ``cdd-s-`` then the spec's prefix and held, so the
    process's reaper removes it once the process ends."""

    def __init__(self, held: FolderHolder) -> None:
        self._held = held

    def made(self, prefix: str = "", dir: str | Path | None = None) -> str:
        """A new folder, as ``tempfile.mkdtemp`` makes it: the spec removes it, or the reaper does once the process
        ends."""
        folder = tempfile.mkdtemp(prefix=f"{SPEC_FOLDER_PREFIX}{prefix}", dir=dir)
        self._held.hold(Path(folder))
        return folder

    def temporary(self, prefix: str = "", dir: str | Path | None = None) -> tempfile.TemporaryDirectory:
        """A new folder, as ``tempfile.TemporaryDirectory`` makes it, removed when its ``with`` block ends or its
        ``cleanup()`` is called, or by the reaper once the process ends."""
        folder = tempfile.TemporaryDirectory(prefix=f"{SPEC_FOLDER_PREFIX}{prefix}", dir=dir)
        self._held.hold(Path(folder.name))
        return folder


# The folders the specs of this process make for themselves.
SPEC_FOLDERS = SpecFolders(HELD_FOLDERS)


# A call that makes a temporary folder with tempfile itself, or an import of the function that does.
_MADE_ALONE = r"tempfile\.(mkdtemp|TemporaryDirectory)\(|from tempfile import[^#]*(mkdtemp|TemporaryDirectory)"

# The files only specs run: the specs and story tests, and the examples, tiers, fixtures and spec support they import.
_SPEC_FILES = (
    "*_spec.py", "*.test.py", "*_examples.py", "*_tiers.py", "*fixture*.py", "**/fixtures/*.py", "story_tests/*.py",
    "*spec_support*.py",
)

# What makes the folders the others make through it, and what is kept but never run.
_LEFT_OUT = (":!space/session/spec_support/*", ":!.retired/*", ":!.sessions/*", ":!.claude/*")


class SpecFilesUnsearchable(Exception):
    """git could not search a repository's spec files: root is not a git checkout, or git is missing."""

    def __init__(self, root: Path, reason: str) -> None:
        super().__init__(f"git grep could not search the spec files of {root}: {reason}")
        self.root = root


class FoldersMadeAlone:
    """The spec files of the repository at root that make a temporary folder with tempfile themselves, which no reaper
    removes when their process ends early: each should make it through *SPEC_FOLDERS*. Read from the files git tracks
    there, as they are on disk."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def files(self) -> list[str]:
        """Each such file, from root, in order."""
        found = subprocess.run(
            ["git", "grep", "-l", "-E", _MADE_ALONE, "--", *_SPEC_FILES, *_LEFT_OUT],
            cwd=self._root, capture_output=True, text=True, encoding="utf-8",
        )
        # git grep answers 1 when nothing matches, and 2 or more when it could not search.
        if found.returncode > 1:
            raise SpecFilesUnsearchable(self._root, found.stderr.strip())
        return sorted(line for line in found.stdout.splitlines() if line.strip())
