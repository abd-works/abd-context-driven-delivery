"""AreaFiles - the files the three areas of a session hold: what its lists name, a delete may take, and a check after an
edit, and a validate naming no file, run on."""

from __future__ import annotations

from pathlib import PurePosixPath
from typing import Iterable

# The project's top folder, which holds every file.
_TOP = ""


class AreaFiles:
    """The files and folders the nodes of a session's areas are written in, each named from the project's top as a page
    names it. A folder holds every file under it, one written later among them: a package's, or the folder an epic's or a
    story's scenarios and tests sit in. While no area holds anything they are every file (``whole``), since the session
    then works on the whole working copy."""

    def __init__(self, files: Iterable[str], folders: Iterable[str]) -> None:
        self._files = frozenset(files)
        self._folders = frozenset(folders)

    @classmethod
    def whole(cls) -> AreaFiles:
        """Every file there is."""
        return cls([], [_TOP])

    def holds(self, path: str) -> bool:
        """Whether the file or folder at path is one of these, or lies in one of these folders."""
        return path in self._files or path in self._folders or self._is_inside(path)

    def within(self, folder: str) -> list[str]:
        """What of folder the areas hold: folder itself when they hold it whole, else each file and folder of theirs in
        it, in path order, one inside another of them left out."""
        if self.holds(folder):
            return [folder]
        under = [path for path in self._files | self._folders if folder == _TOP or path.startswith(f"{folder}/")]
        return sorted(path for path in under if not self._is_inside(path))

    def _is_inside(self, path: str) -> bool:
        above = {"" if str(parent) == "." else str(parent) for parent in PurePosixPath(path).parents} | {_TOP}
        return path != _TOP and not self._folders.isdisjoint(above)
