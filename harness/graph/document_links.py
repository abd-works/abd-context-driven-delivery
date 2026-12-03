"""DocumentLinks. The ``links`` edges between the markdown files the graph reads: one from a file's File node to the
File node of each other file the graph reads that a markdown link of its text points to (``[shelf map](../shelf.md)``),
such as a scenario file's ``Map:`` link to its story map. A link to a page outside the project, to a place in the same
file, or to a file no practice reads draws no edge.

Each practice holds its own File node for a file it reads, so the edge leaves from the File node of each practice that
reads the linking file, and arrives at the File node of the target the same practice holds, or, when it holds none, at
the one the first practice in reading order holds: one edge for each practice reading the link, never one for every
pair of practices.

Made once every practice has read, since a link may cross practices. A whole read links every File node. A refresh
links again the File nodes it read again, those that lost an edge to a File node it dropped, and those whose text
names a file it read or dropped, whose link may now reach a File node it did not before; every other File node keeps
the edges the graph holds."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote

from harness.graph.file_node import FILE_NODE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

LINKS = "links"
# A markdown link's target: the part in brackets after its text, without a title (`[text](target "title")`).
_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'][^)]*)?\)")
# A target that names a page outside the project (`https:`, `mailto:`), not a file.
_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


class DocumentLinks:
    """The links edges one read draws between the File nodes of practices, in the order they read."""

    def __init__(self, graph: Graph, practices: list[PracticeGuidance]) -> None:
        self._graph = graph
        self._practices = practices

    def link(self) -> None:
        held = self._held_by_path()
        changed = self._changed_names()
        for practice in self._practices:
            for node in self._linking(practice, changed):
                for target in self._targets(node, held):
                    self._graph.edges.relate(LINKS, node, target)

    def _held_by_path(self) -> dict[Path, list[Node]]:
        """Each File node every practice holds, by the file's whole path, in the order the practices read."""
        held: dict[Path, list[Node]] = {}
        for practice in self._practices:
            for node in practice.reading.in_graph.nodes(FILE_NODE_TYPE):
                held.setdefault(_path_of(node), []).append(node)
        return held

    def _changed_names(self) -> set[str]:
        """The names of the files the read read again or dropped, across every practice."""
        names: set[str] = set()
        for practice in self._practices:
            in_graph = practice.reading.in_graph
            names.update(node.name for node in in_graph.nodes_read_now() if node.type == FILE_NODE_TYPE)
            names.update(name for kind, name in in_graph.loading.forgotten_names if kind == FILE_NODE_TYPE)
        return names

    def _linking(self, practice: PracticeGuidance, changed: set[str]) -> list[Node]:
        """The File nodes of practice this read links: every one on a whole read of it; on a refresh, those it read
        again, those that lost an edge to a node it dropped, and those whose text names a changed file."""
        in_graph = practice.reading.in_graph
        files = in_graph.nodes(FILE_NODE_TYPE)
        read_now = in_graph.nodes_read_now()
        if len(read_now) == len(in_graph.nodes()):
            return files
        again = {id(node) for node in read_now}
        unlinked = in_graph.loading.unlinked_files
        return [node for node in files if id(node) in again or node.source.file in unlinked or _names_any(node.source.text, changed)]

    def _targets(self, node: Node, held: dict[Path, list[Node]]) -> list[Node]:
        """The File node each link of node's file reaches, one for each file, none for node's own file."""
        found: dict[int, Node] = {}
        folder = _path_of(node).parent
        for target in _LINK.findall(node.source.text):
            if _SCHEME.match(target) or target.startswith("#"):
                continue
            path = (folder / unquote(target.split("#")[0].split("?")[0])).resolve()
            holders = held.get(path, [])
            same = [holder for holder in holders if holder.practice is node.practice]
            reached = (same or holders)[:1]
            for holder in reached:
                if holder is not node:
                    found.setdefault(id(holder), holder)
        return list(found.values())


def _path_of(node: Node) -> Path:
    """The whole path of the file a File node stands for."""
    return Path(node.source.root, node.source.file).resolve()


def _names_any(text: str, names: set[str]) -> bool:
    """Whether text names one of names, file names, anywhere."""
    return any(name in text for name in names)
