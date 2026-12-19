"""ToolFiles - the files a folder of the code must have read before the CDD tool overlay can hang its tools under it."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.graph import Node

from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES
from cdd_guidance.practices.clean_engineering.reading.folder_files import FolderFiles

# A class annotated bare @agent_toolset, which the overlay types as a domain class (``ToolTyping.is_domain_class``).
_TOOLSET_LINE = re.compile(r"^@agent_toolset\s*$", re.MULTILINE)
_PYTHON = frozenset({".py"})


class ToolFiles:
    """The files of one folder of the code, a package or a module, that the overlay reads for it on a graph opened by
    names: the overlay types only classes the graph has read, and opening a folder there reads none of its files, so its
    domain module showed nowhere until a person opened the tool's own class. First the folder's own files whose text
    declares a tool, found by their text alone; once those are read, the files declaring the classes those tools take
    as bases, whose published operations make a tool's shared bases. Only files the graph has not read are named."""

    def __init__(self, folder: Node) -> None:
        self._folder = folder

    def unread(self) -> list[Path]:
        folder = self._folder
        if folder.type not in FOLDER_TYPES or folder.practice is None:
            return []
        reads = folder.graph.reads
        own = FolderFiles(Path(folder.practice.reading.in_graph.source_root) / folder.source.file, _PYTHON).own()
        tools = [file for file in own if _declares_tool(file)]
        unread = [file for file in tools if not reads.has_read(file)]
        return unread or [file for file in self._bases_of(tools) if not reads.has_read(file)]

    def _bases_of(self, tools: list[Path]) -> list[Path]:
        """The files declaring the base classes of every class read from tools."""
        in_graph = self._folder.practice.reading.in_graph
        root = Path(in_graph.source_root)
        named = {file.resolve() for file in tools}
        classes = [node for node in in_graph.nodes("OoadClass") if (root / node.source.file).resolve() in named]
        edges = self._folder.graph.edges
        return list(dict.fromkeys(root / edge.child.source.file for node in classes for edge in edges.from_parent("baseClass", node) if edge.child.source.file))


def _declares_tool(file: Path) -> bool:
    """Whether the text of file declares a class annotated bare @agent_toolset; a file that cannot be read as text
    declares none here, and its read reports it."""
    try:
        return _TOOLSET_LINE.search(file.read_text(encoding="utf-8")) is not None
    except (OSError, UnicodeDecodeError):
        return False
