"""FileTexts. The text of each file the knowledge graph's nodes are written in, kept once, so a node edits its own lines
without reading or rendering its whole file."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from harness.graph.file_lines import long_path

# The line ending a file that ends no line yet is written with.
_NEW_LINE = "\n"


class FileChangedOutside(Exception):
    """A write refused because the file changed by hand since its text was kept, or since the graph read it, so the
    lines given were edited from text the file no longer holds, and writing them would undo the hand edit. It carries
    the text kept, empty when only the graph's read was, and the file's text now."""

    def __init__(self, path: Path, kept: list[str], now: list[str]) -> None:
        self.path = path
        self.kept = kept
        self.now = now
        super().__init__(f"{path} changed by hand since it was read; the hand edit is kept and the file was not written")


class FileTexts:
    """*FileTexts* keeps the text of each file a node of the graph is written in, read the first time it is asked for,
    with the file's modification time and size when it was read or last written. A file changed since is read again
    only once the graph has read it again (as_read); until then it is a hand edit, refused when asked for, and a write
    refuses a file that changed since its text was kept (*FileChangedOutside*), so a hand edit is never written over
    in silence."""

    def __init__(self, as_read: Callable[[Path], bool] = lambda path: True, written: Callable[[Path], None] = lambda path: None) -> None:
        # Each file's lines with their line endings, and its modification time and size, by its resolved path.
        self._lines: dict[Path, list[str]] = {}
        self._stamps: dict[Path, tuple[int, int] | None] = {}
        # Whether the graph's read of a file still holds it as it is.
        self._as_read = as_read
        # Told each file written, which the graph then holds as it is.
        self._written = written
        # The files written while writes are held (``held``), in the order first written; none while they are not.
        self._held: list[Path] | None = None

    def of(self, path: Path) -> list[str]:
        """The file's lines, each with its line ending, as they were kept, or as the file now holds them once the graph
        has read it again; a file that is not there holds none. Refused when the file changed by hand and the graph has
        not read it since."""
        resolved = Path(path).resolve()
        if self._held is not None and resolved in self._held:
            return list(self._lines[resolved])
        stamp = _stamp(resolved)
        if resolved in self._lines and self._stamps[resolved] == stamp:
            return list(self._lines[resolved])
        lines = _read(resolved) if stamp is not None else []
        if stamp is not None and not self._as_read(resolved):
            raise FileChangedOutside(resolved, list(self._lines.get(resolved, [])), lines)
        self._lines[resolved], self._stamps[resolved] = lines, stamp
        return list(lines)

    def new_line(self, path: Path) -> str:
        """The line ending the file's first line ends with, which a line written into it ends with too."""
        for line in self.of(path):
            ending = line[len(line.rstrip("\r\n")):]
            if ending:
                return ending
        return _NEW_LINE

    @contextmanager
    def held(self) -> Iterator[list[Path]]:
        """Hold every write made while the block runs: each file's lines are kept as written and read back from here,
        and each file is written once, as it last reads, when the block ends, even when it ends by a failure, so the
        writes made before the failure are kept. Answers the list of files written, filled when the block ends. A block
        inside another holds its writes for the outer one."""
        if self._held is not None:
            yield []
            return
        self._held = []
        written: list[Path] = []
        try:
            yield written
        finally:
            held, self._held = self._held, None
            for path in held:
                self._written_once(path, self._lines[path])
                written.append(path)

    def write(self, path: Path, lines: list[str]) -> None:
        """Write lines, each with its line ending, as the whole file, and keep them as its text; refused when the file
        changed since its text was kept. While writes are held, the file is written once they are (``held``)."""
        resolved = Path(path).resolve()
        if self._held is None:
            self._written_once(resolved, lines)
            return
        if resolved not in self._held:
            self._refused_if_changed(resolved)
            self._held.append(resolved)
        self._lines[resolved] = list(lines)

    def _written_once(self, resolved: Path, lines: list[str]) -> None:
        """Write lines as the whole file at resolved, and keep them as its text, refused when it changed since."""
        self._refused_if_changed(resolved)
        long_path(resolved.parent).mkdir(parents=True, exist_ok=True)
        with open(long_path(resolved), "w", encoding="utf-8", newline="") as file:
            file.write("".join(lines))
        self._lines[resolved] = list(lines)
        self._stamps[resolved] = _stamp(resolved)
        self._written(resolved)

    def _refused_if_changed(self, resolved: Path) -> None:
        """Refuse a write of the file at resolved that changed since its text was kept, or since the graph read it
        (*FileChangedOutside*)."""
        stamp = _stamp(resolved)
        if resolved in self._stamps and self._stamps[resolved] != stamp:
            raise FileChangedOutside(resolved, list(self._lines[resolved]), _read(resolved) if stamp is not None else [])
        if resolved not in self._stamps and stamp is not None and not self._as_read(resolved):
            raise FileChangedOutside(resolved, [], _read(resolved))


def _stamp(path: Path) -> tuple[int, int] | None:
    """The file's modification time and size; none for a file that is not there."""
    try:
        status = os.stat(long_path(path))
    except FileNotFoundError:
        return None
    return status.st_mtime_ns, status.st_size


def _read(path: Path) -> list[str]:
    with open(long_path(path), encoding="utf-8", newline="") as file:
        return file.read().splitlines(keepends=True)
