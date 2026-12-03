"""RelinkedFiles. The code files whose links a refresh works out again: each file it read again, and each code file
whose text names a class or member those files declare or declared before the refresh, since a call or a statement
there may reach them, or reach another node of that name now that one is gone. A whole read
links every file. Every other file's edges stay as the graph holds them, so a refresh of a few files in a graph of the
whole repository links a handful of files, not every member the graph holds (#124)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading

# The node types whose names a call or a statement can reach a node of: a class named outright, or a member called or
# read.
_LINKED_TYPES = ("OoadClass", "Operation", "Property")
# A name as code writes one.
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class RelinkedFiles:
    """The files a read links, worked out once for the read."""

    def __init__(self, reading: "GraphReading") -> None:
        in_graph = reading.in_graph
        read_now = in_graph.nodes_read_now()
        self._files: set[str] | None = None
        if len(read_now) == len(in_graph.nodes()):
            return
        files = {node.source.file for node in read_now if node.source.file}
        declared = {node.name for node in read_now if node.type in _LINKED_TYPES}
        declared |= {name for kind, name in in_graph.loading.forgotten_names if kind in _LINKED_TYPES}
        held = {node.source.file for node in in_graph.nodes() if node.type in _LINKED_TYPES and node.source.file}
        text_of = reading.code_index.answers.text_of
        self._files = files | {file for file in held - files if declared & set(_WORD.findall(text_of(file)))}

    def links(self, file: str | None) -> bool:
        """Whether the read links what the code of file reaches: every file on a whole read."""
        return self._files is None or file in self._files
