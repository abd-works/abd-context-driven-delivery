"""FileTexts. The text of each file the knowledge graph's nodes are written in, kept once, so a node edits its own lines
without reading or rendering its whole file."""

from __future__ import annotations

import os
from pathlib import Path

from harness.graph.file_lines import long_path

# The line ending a file that ends no line yet is written with.
_NEW_LINE = "\n"


class FileChangedOutside(Exception):
    """A write refused because the file changed since its text was kept, so the lines given were edited from text the
    file no longer holds, and writing them would undo the other change."""

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"{path} changed since it was read; read it again before writing it")


class FileTexts:
    """*FileTexts* keeps the text of each file a node of the graph is written in, read the first time it is asked for,
    with the file's modification time and size when it was read or last written. A file another hand changed since is
    read again when asked for, alone: no file related to it is read. A write refuses a file that changed since its text
    was kept (*FileChangedOutside*)."""

    def __init__(self) -> None:
        # Each file's lines with their line endings, and its modification time and size, by its resolved path.
        self._lines: dict[Path, list[str]] = {}
        self._stamps: dict[Path, tuple[int, int]] = {}

    def of(self, path: Path) -> list[str]:
        """The file's lines, each with its line ending, as the file now holds them; a file that is not there holds none."""
        resolved = Path(path).resolve()
        stamp = _stamp(resolved)
        if resolved not in self._lines or self._stamps.get(resolved) != stamp:
            self._lines[resolved] = _read(resolved) if stamp is not None else []
            self._stamps[resolved] = stamp
        return list(self._lines[resolved])

    def new_line(self, path: Path) -> str:
        """The line ending the file's first line ends with, which a line written into it ends with too."""
        for line in self.of(path):
            ending = line[len(line.rstrip("\r\n")):]
            if ending:
                return ending
        return _NEW_LINE

    def write(self, path: Path, lines: list[str]) -> None:
        """Write lines, each with its line ending, as the whole file, and keep them as its text; refused when the file
        changed since its text was kept."""
        resolved = Path(path).resolve()
        if self._stamps.get(resolved, _stamp(resolved)) != _stamp(resolved):
            raise FileChangedOutside(resolved)
        long_path(resolved.parent).mkdir(parents=True, exist_ok=True)
        with open(long_path(resolved), "w", encoding="utf-8", newline="") as file:
            file.write("".join(lines))
        self._lines[resolved] = list(lines)
        self._stamps[resolved] = _stamp(resolved)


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
