"""DocumentFiles: the File node the graph holds for any file of the working copy a view opens (``graph.documents``).
A file a practice reads is held by that practice's File node, which the build links (*DocumentLinks*); any other file,
such as a note no practice reads or a code file whose story test links its domain terms, is held by a File node the graph
reads itself when a view first asks for it, which no practice holds, saves with no practice and is read again once the
file was written since. Each File node keeps its heading sections with their anchors (``sections``), and the links it
writes reach nodes through ``links`` edges, so the Files app folds headings and opens links in place from the graph
alone. The links a practice's File node writes to a file no practice holds, and every link of a File node no practice
holds, are drawn here, apart from the practices' edges, since a node no practice holds is not saved with the graph."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.document_links import LINKS, DocumentLinks
from harness.graph.documents_read import DocumentsRead
from harness.graph.edge import EdgeIndex, EdgeType
from harness.graph.file_node import FILE_NODE_TYPE
from harness.markdown.markdown import HeadingSection, MarkdownText
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.edge import Edge, EdgeFacts
    from harness.graph.graph import Graph, Node

# The fact a File node keeps of its heading sections, each ``[anchor, start_line, end_line]``.
SECTIONS = "sections"
MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})


class DocumentFiles:
    """The File nodes the graph holds for files no practice reads, and the links edges drawn to or from them."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._own: dict[Path, Node] = {}
        self._read = DocumentsRead()
        self._edges = EdgeIndex(lambda: None, lambda node: None, lambda node: None)
        self._linked: set[int] = set()
        # Calls on several server threads ask for files at once; one at a time reads or forgets what is held.
        self._holding = threading.RLock()

    def file_node(self, path: Path) -> Node | None:
        """The File node of the file at path, linked to what each link it writes reaches: the File node of the first
        practice that reads it, else one the graph reads itself; none when the file is not there."""
        node = self.target(path)
        if node is not None and id(node) not in self._linked:
            self._forget_when_written()
            self._link(node)
            # A missing link found first is a new fact of a practice's node, and a fact changed forgets what is held
            # here, the links just drawn with it; linked again, the node holds that fact already.
            if id(node) not in self._linked:
                self._link(node)
        return node

    def _link(self, node: Node) -> None:
        self._linked.add(id(node))
        DocumentLinks(self._graph, list(self._graph.practices.opened.values())).link_beyond(node)

    def target(self, path: Path) -> Node | None:
        """The File node of the file at path, as file_node answers it, without linking it: a link reaches it."""
        path = whole_path(path)
        held = self._held(path)
        if held is not None:
            return held
        if not path.is_file():
            return None
        self._forget_when_written()
        return self.held_by_none(path)

    def held_by_none(self, path: Path) -> Node:
        """The File node of the file at path, a whole path, which is there and which no practice holds, as the graph last
        read it: what a link pass follows each link to, once file_node saw that no file read was written since. Asked
        again for each link, the 750 links of this repository's story map took 3 s (card 300fb6bcbc31)."""
        with self._holding:
            if path not in self._own:
                self._own[path] = self._read_file(path)
            return self._own[path]

    def _forget_when_written(self) -> None:
        """Forget what is held here once a file read here was written since."""
        with self._holding:
            if any(self._read.is_written_since(str(read), read) for read in list(self._own)):
                self.forget()

    def links(self, node: Node) -> list[Edge]:
        """The links edges leaving node: those the build drew between practices' nodes, then those drawn here."""
        return [*self._graph.edges.from_parent(LINKS, node), *self._edges.from_parent(LINKS, node)]

    def relate(self, parent: Node, child: Node, facts: EdgeFacts) -> None:
        """Draw a links edge from parent to child, one of them a File node no practice holds."""
        self._edges.record(EdgeType.from_kind(LINKS, "relationship"), parent, child, facts)

    def sections(self, node: Node) -> list[HeadingSection]:
        """Each heading's section of node's file, a markdown file, with the anchor a link names it by; none for a file
        in another language, where a line opening with # is a comment."""
        if not node.has_fact(SECTIONS):
            self.keep_sections(node)
        return [HeadingSection(*section) for section in node.get_fact(SECTIONS)]

    def keep_sections_where_none(self, nodes: list[Node]) -> None:
        """Keep the heading sections of each of nodes, a practice's File nodes, that keeps none: every File node a
        practice holds keeps them once a read is done, whether the read linked it or not, so a refresh and a fresh build
        of the same files hold the same facts, as a load of a folder links only the files it counts read (card
        8aaf12d6c750)."""
        for node in nodes:
            if not node.has_fact(SECTIONS):
                self.keep_sections(node)

    def keep_sections(self, node: Node) -> None:
        """Read again the heading sections of node's file, as it reads now."""
        markdown = Path(node.source.file).suffix.lower() in MARKDOWN_SUFFIXES
        sections = MarkdownText(node.source.text).sections() if markdown else []
        node.set_fact(SECTIONS, [list(section) for section in sections])

    def forget(self) -> None:
        """Forget every File node read here and every edge drawn here: what the graph holds changed."""
        with self._holding:
            self._own = {}
            self._read.forget()
            self._edges.clear()
            self._linked = set()

    def _held(self, path: Path) -> Node | None:
        """The File node of the first practice that reads the file at path."""
        for practice in self._graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            root = in_graph.source_root_path
            if root is None or not path.is_relative_to(whole_path(root)):
                continue
            held = in_graph.file_node(path.relative_to(whole_path(root)).as_posix())
            if held is not None:
                return held
        return None

    def _read_file(self, path: Path) -> Node:
        """A File node, no practice's, for the whole file at path, named from the graph's folder when it sits there."""
        from harness.graph.graph import Node, Source

        folder = self._graph.scope.folder
        root = whole_path(folder) if folder is not None and path.is_relative_to(whole_path(folder)) else path.parent
        relative = path.relative_to(root).as_posix()
        self._read.read(str(path), path)
        return Node(None, {"type": FILE_NODE_TYPE, "node_id": f"documents:{FILE_NODE_TYPE}:{relative}", "name": path.name}, Source.whole_file(relative, str(root)))
