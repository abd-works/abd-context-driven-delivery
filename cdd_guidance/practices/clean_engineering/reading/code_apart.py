"""CodeApart. The code of some files read on a graph of its own, to answer whose member each line names. A rename of a
common name asks it of a hundred files and more, and reading them into the session's graph links again, at each read, the
calls of every file that reaches what it brings: 154 files took 46 s there and take 8 s here (card e8ba6f4fecb3)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.call_links import ClassLinks
from cdd_guidance.practices.clean_engineering.reading.code_read import CodeRead
from harness.graph.graph import Graph
from harness.graph.load_scope import LoadScope
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import Module
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex, GraphReading
    from harness.graph.graph import Node


class CodeApart:
    """The code of the files read so far of the project whose class model reading reads: its classes, their members and
    what each class extends, as ``index`` finds them. No call of it is linked and nothing of it is measured or saved.
    nodes_held gives the nodes the session's graph holds of a file, of which it adds the other practices'."""

    def __init__(self, reading: "GraphReading", nodes_held: "Callable[[str], list[Node]]") -> None:
        self._nodes_held = nodes_held
        self._root = whole_path(reading.in_graph.source_root)
        self._practice_key = reading.practice.key
        # What each file read parses into, kept for the next read, which makes the graph again.
        self._parsed: dict[Path, "Module | None"] = {}
        self._files: dict[Path, None] = {}
        self._made: "GraphReading | None" = None

    @property
    def _reading(self) -> "GraphReading":
        """The reading of the graph made of the files, made again once there are more."""
        if self._made is None:
            self._made = self._read()
        return self._made

    @property
    def index(self) -> "CodeIndex":
        return self._reading.code_index

    def has_read(self, file: Path) -> bool:
        return whole_path(file) in self._files

    def read(self, files: Iterable[Path]) -> bool:
        """Read each of files not read yet as well; whether there was one."""
        added = [path for path in dict.fromkeys(map(whole_path, files)) if path not in self._files and path.is_file()]
        if added:
            self._files.update(dict.fromkeys(added))
            self._made = None
        return bool(added)

    def nodes_of(self, relative: str) -> "list[Node]":
        """The nodes written in the file at relative, from the project's folder."""
        named = self._reading.in_graph.naming_lines_of(relative)
        beside = [node for node in self._nodes_held(relative) if node.practice.key != self._practice_key]
        return beside + [node for node in named if node.source is not None and node.source.file == relative and node.source.start_line]

    def _read(self) -> "GraphReading":
        graph = Graph()
        graph.schema_edges.syncs = False
        graph.scope = LoadScope(self._root, self._files)
        practice = graph.practices.named(self._practice_key)
        graph.practices.choose({practice: self._root})
        reading = practice.reading
        reading.in_graph.offer_node_types(reading.node_types)
        reading.code_index.follows_files_not_read = True
        CodeRead(reading, self._parsed).read()
        ClassLinks(reading).link()
        return reading


class CodeHeld:
    """The code as the session's graph holds it, every file of it read, asked as ``CodeApart`` is."""

    def __init__(self, index: "CodeIndex", nodes_of: "Callable[[str], list[Node]]") -> None:
        self.index = index
        self.nodes_of = nodes_of

    def has_read(self, file: Path) -> bool:
        return True

    def read(self, files: Iterable[Path]) -> bool:
        return False
