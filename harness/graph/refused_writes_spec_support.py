"""Writes the system refuses, for the examples of an edit that fails partway, or whose file waits."""

import errno
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from harness.graph import file_texts, render_stamps
from harness.process.file_swap import FileSwap


def writes_refused(*files: Path) -> Iterator[None]:
    """Have the system refuse each write of files through a graph's texts, as it does on a full drive, so the edit
    fails."""
    return _refused(files, OSError(errno.ENOSPC, "No space left on device"))


def files_held_open(*files: Path) -> Iterator[None]:
    """Have the system refuse each write of files through a graph's texts, and of drawings through its render stamps, as
    it does a file another program holds open, so the file waits."""
    return _refused(files, PermissionError(errno.EACCES, "the file is held open"))


class NoFilesWait:
    """The files that wait (*FilesWaiting*) of a graph a spec stands in for: none ever does."""

    branch = ""
    failures: tuple = ()

    def tried(self) -> list[Path]:
        return []

    def is_waiting(self, path: Path) -> bool:
        return False

    def edited_as_read(self, path: Path, kept: str | None) -> bool:
        return False

    def edit_over(self) -> list[Path]:
        return []

    def not_written_of(self, edit: object) -> list[str]:
        return []

    def written_together(self, noted: object = None) -> None:
        """Nothing is held until the edit is over."""

    def joined_since(self, edit: object) -> list[Path]:
        return []

    def tell_those_of(self, edit: object) -> None:
        """Nothing waits, so nothing is told."""


class NothingTakenOut:
    """The edits taken out (*EditsTakenOut*) of a graph a spec stands in for: nobody saves an old copy."""

    def after_edit(self) -> None:
        """Nothing was taken out, so nothing is told."""


@contextmanager
def _refused(files: tuple[Path, ...], failure: OSError) -> Iterator[None]:
    held = {file.resolve() for file in files}

    class Refusing(FileSwap):
        def write_bytes(self, data: bytes) -> None:
            self._refused()
            super().write_bytes(data)

        def write_text(self, text: str, newline: str | None = None) -> None:
            self._refused()
            super().write_text(text, newline)

        def _refused(self) -> None:
            if self._target.resolve() in held:
                raise type(failure)(*failure.args, str(self._target))

    file_texts.FileSwap = render_stamps.FileSwap = Refusing
    try:
        yield
    finally:
        file_texts.FileSwap = render_stamps.FileSwap = FileSwap
