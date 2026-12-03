"""DocumentLinks. The ``links`` edges a markdown file the graph reads writes to the files it links to: one from the
file's File node to the node each link reaches, such as a scenario file's ``Map:`` link to its story map. A link that
names a heading (``[shelf epic](../shelf/story-map.md#e-stock-shelf)``) reaches the node read from that heading, and a
link that names none reaches the target's File node. Each edge keeps the lines the file writes the link on
(``named_on``) and, for each, the link's words (``link_words``), so a view opens the target in place under the line
without reading the file. A link whose file is not there, or whose heading the target does not have, is kept on the
linking File node as a missing link (``missing_links``): its line, its words, its target as written and what is missing.
A link to a page outside the project or to a place in the same file is none.

Each practice holds its own File node for a file it reads, so the edge leaves from the File node of each practice that
reads the linking file, and arrives at the File node of the target the same practice holds, or, when it holds none, at
the one the first practice in reading order holds: one edge for each practice reading the link, never one for every
pair of practices.

Made once every practice has read, since a link may cross practices. A whole read links every File node. A refresh
links again the File nodes it read again, those that lost an edge to a File node it dropped, and those whose text
names a file it read or dropped, whose link may now reach a File node it did not before; every other File node keeps
the edges the graph holds."""

from __future__ import annotations

import posixpath
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.edge import NAMED_ON_FACT
from harness.graph.file_node import FILE_NODE_TYPE, HOLDS
from harness.markdown.markdown import MarkdownLink, MarkdownText

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

LINKS = "links"
# The fact a links edge keeps of the words its link writes on each line, written ``<line> <words>``: one value for each
# line, beside the line itself in ``named_on``.
LINK_WORDS = "link_words"
# The fact a File node keeps of the links it writes whose target is not there.
MISSING_LINKS = "missing_links"


class DocumentLinks:
    """The links edges one read draws from the File nodes of practices, in the order they read."""

    def __init__(self, graph: Graph, practices: list[PracticeGuidance]) -> None:
        self._graph = graph
        self._practices = practices
        self._documents: dict[int, MarkdownText] = {}

    def link(self) -> None:
        held = self._held_by_path()
        changed = self._changed_names()
        for practice in self._practices:
            for node in self._linking(practice, changed):
                self._link_file(node, held)

    def _link_file(self, node: Node, held: dict[Path, list[Node]]) -> None:
        """Draw an edge from node to what each link of its file reaches, and keep on node the links whose target is
        not there."""
        missing = []
        for link in self._document(node).links():
            reached = self._reached(node, link, held)
            if isinstance(reached, str):
                missing.append({"line": link.line, "words": link.words, "link": link.target, "missing": reached})
            elif reached is not None and reached is not node:
                self._graph.edges.relate(LINKS, node, reached, {NAMED_ON_FACT: [str(link.line)], LINK_WORDS: [f"{link.line} {link.words}"]})
        if missing:
            node.keep_fact(MISSING_LINKS, missing)
        else:
            node.forget_fact(MISSING_LINKS)

    def _reached(self, node: Node, link: MarkdownLink, held: dict[Path, list[Node]]) -> Node | str | None:
        """The node link reaches from node's file: the node read from the heading it names, else the target's File
        node; what is missing when its file or heading is not there; none for a file outside the project, or one there
        that no practice reads."""
        named = posixpath.normpath(posixpath.join(posixpath.dirname(node.source.file), link.file))
        if named.startswith(".."):
            return None
        path = Path(node.source.root, named).resolve()
        holders = held.get(path, [])
        if not holders:
            return None if path.exists() else f"{named} is not there"
        target = ([holder for holder in holders if holder.practice is node.practice] or holders)[0]
        if not link.anchor:
            return target
        lines = self._document(target).anchored_lines(link.anchor)
        if lines is None:
            return f"{target.source.file} has no heading #{link.anchor}"
        return next((child for child in self._held_in(target) if child.source is not None and child.source.start_line == lines[0]), target)

    def _held_in(self, file_node: Node) -> list[Node]:
        """The nodes file_node's file was read into."""
        return [edge.child for edge in self._graph.edges.from_parent(HOLDS, file_node)]

    def _document(self, file_node: Node) -> MarkdownText:
        """The text of file_node's file as a markdown document, read once a link pass."""
        if id(file_node) not in self._documents:
            self._documents[id(file_node)] = MarkdownText(file_node.source.text)
        return self._documents[id(file_node)]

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


def _path_of(node: Node) -> Path:
    """The whole path of the file a File node stands for."""
    return Path(node.source.root, node.source.file).resolve()


def _names_any(text: str, names: set[str]) -> bool:
    """Whether text names one of names, file names, anywhere."""
    return any(name in text for name in names)
