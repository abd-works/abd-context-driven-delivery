"""The temporary folders specs make for themselves, each told to the spec process's reaper, so it is removed once the
process ends, however it ends, as well as when the spec removes it.

Specs that called ``tempfile.mkdtemp`` or ``tempfile.TemporaryDirectory`` themselves left about 70,000 folders in
%TEMP% (card 968f322736bd): a folder an example removes in its ``after`` hook stays when the process is killed first, or
when the spec never removes it, and a run outside ``scripts/test.ps1`` has no run folder that takes them all away. A spec
makes its folders through *SPEC_FOLDERS* instead, which answers just what tempfile answers, so nothing else in the spec
changes; *FoldersMadeAlone* names each spec file that still calls tempfile itself."""

from __future__ import annotations

import contextlib
import functools
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Iterator, Protocol

from space.session.spec_support.folder_reaper import HELD_FOLDERS, SPEC_FOLDER_PREFIX, remove_folder


class FolderHolder(Protocol):
    """What has a folder removed once its process ends: *HeldFolders* in a spec run."""

    def hold(self, folder: Path) -> None: ...


class SpecFolders:
    """Makes a spec's temporary folders as tempfile does, each named ``cdd-s-`` then the spec's prefix and held, so the
    process's reaper removes it once the process ends."""

    def __init__(self, held: FolderHolder) -> None:
        self._held = held
        # Each folder made with the thread that made it, in order, until a removal of the folders that thread made since a
        # point lets go of them (*FoldersMadeSince*).
        # The thread is the object, not its number: Python gives a finished thread's number to the next thread, which
        # would then remove the folders of one that is gone.
        self._made: list[tuple[threading.Thread, Path]] = []
        # The list is changed by every thread that makes or removes a folder.
        self._lock = threading.Lock()

    def made(self, prefix: str = "", dir: str | Path | None = None) -> str:
        """A new folder, as ``tempfile.mkdtemp`` makes it: the spec removes it, or the reaper does once the process
        ends."""
        folder = tempfile.mkdtemp(prefix=f"{SPEC_FOLDER_PREFIX}{prefix}", dir=dir)
        self._kept(Path(folder))
        return folder

    def made_to_outlive(self, prefix: str = "") -> str:
        """A new folder this process hands to another process, which removes it, such as the cdd home the spec support
        command installs for a spec in another language and its stop command removes. It is not held for this process's
        reaper, which would remove it as soon as this process ends, before the other process has used it."""
        return tempfile.mkdtemp(prefix=f"{SPEC_FOLDER_PREFIX}{prefix}")

    def temporary(self, prefix: str = "", dir: str | Path | None = None) -> tempfile.TemporaryDirectory:
        """A new folder, as ``tempfile.TemporaryDirectory`` makes it, removed when its ``with`` block ends or its
        ``cleanup()`` is called, or by the reaper once the process ends."""
        folder = tempfile.TemporaryDirectory(prefix=f"{SPEC_FOLDER_PREFIX}{prefix}", dir=dir)
        self._kept(Path(folder.name))
        return folder

    def since(self) -> FoldersMadeSince:
        """The folders made from now on, for an example's ``after.each`` to remove together once its ``before.each``
        took them, as ``self.made = SPEC_FOLDERS.since()``: a spec whose examples each make a project and remove none
        leaves a folder for each example until the process ends, and a run killed first leaves them all."""
        with self._lock:
            return FoldersMadeSince(self, len(self._made), threading.current_thread())

    @contextlib.contextmanager
    def removing_those_made(self) -> Iterator[None]:
        """Remove, when the block ends, each folder this thread made inside it, as a story test's scenario does
        (``story_tests/story_fixtures.py``): a scenario's folders go with it, not at the end of the process."""
        since = self.since()
        try:
            yield
        finally:
            since.remove()

    def cleaned(self, helper):
        """A helper function that removes each folder it made once it answers, as ``@SPEC_FOLDERS.cleaned``: a spec's
        helper that makes a project for every call leaves one folder for each call until the process ends otherwise."""
        @functools.wraps(helper)
        def removing(*arguments, **named):
            since = self.since()
            try:
                return helper(*arguments, **named)
            finally:
                since.remove()
        return removing

    def remove_from(self, start: int, thread: threading.Thread) -> None:
        """Remove each folder the thread made from the start'th folder on, with all it holds, and let go of them. A folder
        another thread made stays: it is that thread's example's to remove, and removing it here takes it from under
        the example still using it."""
        with self._lock:
            mine = [folder for maker, folder in self._made[start:] if maker is thread]
            self._made[start:] = [made for made in self._made[start:] if made[0] is not thread]
        for folder in mine:
            remove_folder(folder)

    def _kept(self, folder: Path) -> None:
        self._held.hold(folder)
        with self._lock:
            self._made.append((threading.current_thread(), folder))


class FoldersMadeSince:
    """The folders *SpecFolders* made since a point, such as the start of an example, removed together by ``remove``.
    A folder made before that point, such as one a ``before.all`` made for every example, stays, as does one another
    thread made."""

    def __init__(self, folders: SpecFolders, start: int, thread: threading.Thread) -> None:
        self._folders = folders
        self._start = start
        self._thread = thread

    def remove(self) -> None:
        """Remove each folder made since this point, with all it holds: in an ``after.each``, after the sessions that
        hold its project are let go (``ExampleHome.close``)."""
        self._folders.remove_from(self._start, self._thread)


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
