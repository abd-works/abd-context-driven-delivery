"""ProjectTexts. The texts of a project's files that name one of its folders or files, which a module's move or removal
reads once to change or to tell each."""

from __future__ import annotations

import os
import re
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.edit_in_log import LOSSLESS
from harness.graph.file_lines import bytes_at, long_path, walk
from harness.graph.persistent_node import DRAWN_FORMATS
from harness.graph.skipped_folders import CONTEXT_FOLDER, SKIPPED_FOLDERS
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# Of the folders no read of the project enters, those whose files the project's people write all the same, so a file
# there that names a module follows its move.
_WRITTEN_BY_PEOPLE = frozenset({CONTEXT_FOLDER, "_examples", "fixtures", "catalog-examples", "templates", "seeds", "design-canvas", "external"})
# The folders whose files nobody writes for the project by hand: the work of sessions, what an install writes for an
# IDE, and what a build, a test run or a package manager leaves.
_NOT_SEARCHED = (SKIPPED_FOLDERS - _WRITTEN_BY_PEOPLE) | {".claude", ".kilo", ".ruff_cache", ".retired", "venv"}
# Past this many bytes a file is data a program wrote, not a text that names a module.
_LONGEST_TEXT = 2_000_000
# A file with a zero byte among its first ones is no text.
_FIRST_BYTES = 8000


class ProjectTexts:
    """The texts of the project at root, as graph's edits leave them."""

    def __init__(self, graph: "Graph", root: Path) -> None:
        self._graph, self._root = graph, root

    def from_root(self, path: str | Path) -> str:
        return Path(os.path.relpath(path, self._root)).as_posix()

    def text(self, file: str) -> str:
        """What file, by its path from the project, holds."""
        self._graph.file_texts.write_held()
        return bytes_at(self._root / file).decode("utf-8", LOSSLESS)

    def naming(self, path: str, whole_folder: str = "") -> Iterator[tuple[str, str]]:
        """Each text that writes the last part of path, a folder or a file, with what it holds, and every text in
        whole_folder: the files themselves, since a graph opened by names has read few of them. A file kept by no
        person's hand, one longer than a text a person writes, and one that is no text are passed."""
        self._graph.file_texts.write_held()
        name = PurePosixPath(path).name
        spelled = [each.encode() for each in dict.fromkeys((name, name.replace("_", "-")))]
        named = re.compile(b"|".join(rb"(?<!\w)%s(?!\w)" % re.escape(each) for each in spelled))
        for folder, folders, names in walk(self._root):
            relative = "" if Path(folder) == self._root else f"{self.from_root(folder)}/"
            folders[:] = [each for each in folders if each not in _NOT_SEARCHED or _is_in(f"{relative}{each}", whole_folder)]
            for each in names:
                file, is_wanted = f"{relative}{each}", _is_in(f"{relative}{each}", whole_folder)
                if not is_wanted and long_path(self._root / file).stat().st_size > _LONGEST_TEXT:
                    continue
                data = bytes_at(self._root / file)
                if b"\0" not in data[:_FIRST_BYTES] and (is_wanted or any(each in data for each in spelled) and named.search(data)):
                    yield file, data.decode("utf-8", LOSSLESS)


def is_drawing(file: str) -> bool:
    """Whether file is a drawing, which its model draws again and no line of which a person reads."""
    return Format.from_extension(PurePosixPath(file).suffix).name in DRAWN_FORMATS


def _is_in(path: str, folder: str) -> bool:
    return bool(folder) and (path == folder or path.startswith(f"{folder}/"))
