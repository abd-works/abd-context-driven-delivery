"""DocumentLinks. The ``links`` edges a markdown file the graph reads writes to the files it links to: one from the
file's File node to the node each link reaches, such as a scenario file's ``Map:`` link to its story map. A link that
names a heading (``[shelf epic](../shelf/story-map.md#e-stock-shelf)``) reaches the node read from that heading, and a
link that names none reaches the target's File node. Each edge keeps the lines the file writes the link on
(``named_on``) and, for each, the link's words (``link_words``), so a view opens the target in place under the line
without reading the file. A link whose file is not there, or whose heading the target does not have, is kept on the
linking File node as a missing link (``missing_links``): its line, its words, its target as written and what is missing.
A link to a page outside the project or to a place in the same file is none. Each File node it links keeps its heading
sections (``sections``), which a link's heading is found by.

A code file writes links too: a story test's step links its domain terms, and its header names its story map or its
model (``# Model: ../.context/kanban-model.md``). No practice holds a File node for a code file, so the graph's
*DocumentFiles* holds one, and links it here (``link_beyond``) with the links a practice's File node writes to a file
no practice holds; in code only a link to a file that is there counts, since code can read as a link
(``handlers[name](event)``).

Each practice holds its own File node for a file it reads, so the edge leaves from the File node of each practice that
reads the linking file, and arrives at the File node of the target the same practice holds, or, when it holds none, at
the one the first practice in reading order holds: one edge for each practice reading the link, never one for every
pair of practices.

Made once every practice has read, since a link may cross practices. A whole read links every File node. A refresh
links again the File nodes it read again, following each of their links, and those that lost an edge to a File node it
dropped or whose text names a file it read or dropped, following only their links to those files, which alone can reach
a node they did not before; every other File node, and every other link, keeps the edges and missing links the graph
holds."""

from __future__ import annotations

import posixpath
import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.edge import NAMED_ON_FACT
from harness.graph.file_node import FILE_NODE_TYPE, HOLDS
from harness.markdown.markdown import MarkdownLink, MarkdownText
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.guidance.guidance import PracticeGuidance

LINKS = "links"
# The fact a links edge keeps of the words its link writes on each line, written ``<line> <words>``: one value for each
# line, beside the line itself in ``named_on``.
LINK_WORDS = "link_words"
# The fact a links edge keeps of the target its link writes on each line, written ``<line> <target>``, such as
# ``3 ../domain-model.md#cart``, so a view opens the heading the line names.
LINK_TARGETS = "link_targets"
# The fact a File node keeps of the links it writes whose target is not there.
MISSING_LINKS = "missing_links"
MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})
# The line of a story test's header that names its story map or its model: ``# Map: ../.context/story-map.md#s-...``.
_HEADER_LINK = re.compile(r"^\s*(?:#|//|\*)\s*(Map|Model):\s*([^\s#:]+)(?:#(\S+))?\s*$")


class DocumentLinks:
    """The links edges one read draws from the File nodes of practices, in the order they read."""

    def __init__(self, graph: Graph, practices: list[PracticeGuidance]) -> None:
        self._graph = graph
        self._practices = practices
        self._documents: dict[int, MarkdownText] = {}
        # The whole path of each file a link or a File node names, by its root and its path from there, resolved once a
        # link pass: every story file links to the story map, 1,125 resolves of a story map edited by hand on this
        # repository (card a9d45fb6a011).
        self._whole_paths: dict[tuple[str, str], Path] = {}

    def link(self) -> None:
        """Keep the heading sections of each File node this read read, and of each the practice holds with none kept,
        and draw the edges between the practices' nodes its links reach."""
        changed = self._changed_names()
        for practice in self._practices:
            read_again = self._read_again(practice)
            for node in self._linking(practice, changed, read_again):
                # A file the refresh did not read keeps the sections it had, as its text does.
                whole = read_again is None or id(node) in read_again
                if whole:
                    self._graph.documents.keep_sections(node)
                self._link_file(node, beyond=False, only=None if whole else self._changed_paths)
            self._graph.documents.keep_sections_where_none(practice.reading.in_graph.nodes(FILE_NODE_TYPE))

    def drawn_again(self, node: Node) -> None:
        """Draw the links edges leaving node, a practice's File node, again from its file as it now reads, once an edit
        wrote its links, as a read of the file draws them: each edge a link no longer writes taken off, none drawn
        twice, and the links whose target is not there kept on node."""
        index = node.practice.reading.in_graph.edge_index
        index.drop_edges(list(index.from_parent(LINKS, node)))
        self._documents.pop(id(node), None)
        node.source.forget_text()
        self._link_file(node, beyond=False)

    def link_beyond(self, node: Node) -> None:
        """Draw the edges the build leaves to the graph's *DocumentFiles*: from node, a practice's File node, to each
        file no practice holds a File node for that its links reach; from node, a File node no practice holds, to
        everything its links reach; either way keeping on it the links whose target is not there, a heading missing
        from a file no practice holds among them, which the build, reaching no such file, never sees."""
        self._link_file(node, beyond=True)

    def _link_file(self, node: Node, beyond: bool, only: set[Path] | None = None) -> None:
        """Draw an edge from node to what each link of its file reaches, and keep on node the links whose target is
        not there. Beyond the build every link is followed again, so what it keeps holds the build's missing links too:
        a story map's link to a heading a domain model no practice read does not have was kept by neither (card
        4c5738cf56a8). With only, the whole paths of the files a refresh read, added or dropped, node follows only its
        links to those, and keeps what it holds of the others: a refresh of a UX map or a domain model followed every
        link of each file that named it, 876 links on this repository (card 400e2767a734)."""
        markdown = Path(node.source.file).suffix.lower() in MARKDOWN_SUFFIXES
        missing = [] if only is None else [kept for kept in node.get_fact(MISSING_LINKS) or [] if self._path_named(node, kept["link"].split("#")[0]) not in only]
        for link in self._links_of(node, markdown):
            if only is not None and self._path_named(node, link.file) not in only:
                continue
            reached = self._reached(node, link, beyond)
            if isinstance(reached, str):
                missing.append({"line": link.line, "words": link.words, "link": link.target, "missing": reached})
            elif reached is not None and reached is not node and not (beyond and node.practice is not None and reached.practice is not None):
                self._relate(node, reached, {NAMED_ON_FACT: [str(link.line)], LINK_WORDS: [f"{link.line} {link.words}"], LINK_TARGETS: [f"{link.line} {link.target}"]})
        if missing and markdown:
            node.keep_fact(MISSING_LINKS, sorted(missing, key=lambda kept: kept["line"]))
        else:
            node.forget_fact(MISSING_LINKS)

    def _relate(self, node: Node, reached: Node, facts: dict[str, list[str]]) -> None:
        """Draw the links edge from node to reached: on the practices' edges when both are a practice's, else on the
        graph's *DocumentFiles*."""
        if node.practice is not None and reached.practice is not None:
            self._graph.edges.relate(LINKS, node, reached, facts)
        else:
            self._graph.documents.relate(node, reached, facts)

    def _links_of(self, node: Node, markdown: bool) -> list[MarkdownLink]:
        """The links node's file writes: its markdown links, and in code the header lines naming a story map or a
        model, in line order."""
        links = self._document(node).links()
        if markdown:
            return links
        lines = enumerate(node.source.text.splitlines(), start=1)
        headers = [MarkdownLink(number, *written.groups(default="")) for number, line in lines for written in [_HEADER_LINK.match(line)] if written]
        return sorted([*links, *headers], key=lambda link: link.line)

    def _reached(self, node: Node, link: MarkdownLink, beyond: bool) -> Node | str | None:
        """The node link reaches from node's file: the node read from the heading it names, else the target's File
        node; what is missing when its file or heading is not there; none for a file outside the project. A file no
        practice reads is reached beyond the build, through the File node the graph's *DocumentFiles* holds for it."""
        named = posixpath.normpath(posixpath.join(posixpath.dirname(node.source.file), link.file))
        if named.startswith(".."):
            return None
        path = self._whole_path(node.source.root, named)
        holders = self._held_by_path.get(path, [])
        if holders:
            target = ([holder for holder in holders if holder.practice is node.practice] or holders)[0]
        elif not path.is_file():
            return f"{named} is not there"
        elif beyond:
            target = self._graph.documents.held_by_none(path)
        else:
            return None
        if not link.anchor:
            return target
        section = next((section for section in self._graph.documents.sections(target) if section.anchor == link.anchor), None)
        if section is None:
            return f"{_named_from(node, target)} has no heading #{link.anchor}"
        return next((child for child in self._held_in(target) if child.source is not None and child.source.start_line == section.start_line), target)

    def _path_named(self, node: Node, file: str) -> Path | None:
        """The whole path of file, as a link of node's file names it; none for a file outside the project."""
        named = posixpath.normpath(posixpath.join(posixpath.dirname(node.source.file), file))
        return None if named.startswith("..") else self._whole_path(node.source.root, named)

    @cached_property
    def _changed_paths(self) -> set[Path]:
        """The whole path of each file the refresh read again, added or dropped: each File node read now, and each file
        the refresh names, there or not, resolved only when no File node read now gave it."""
        paths: set[Path] = set()
        for practice in self._practices:
            paths.update(self._whole_path(node.source.root, node.source.file) for node in practice.reading.in_graph.nodes_read_now(FILE_NODE_TYPE))
        named = (Path(file) for file in self._graph.scope.named or [])
        return paths | {file if file in paths else whole_path(file) for file in named}

    def _held_in(self, file_node: Node) -> list[Node]:
        """The nodes file_node's file was read into."""
        return [edge.child for edge in self._graph.edges.from_parent(HOLDS, file_node)]

    def _document(self, file_node: Node) -> MarkdownText:
        """The text of file_node's file as a markdown document, read once a link pass."""
        if id(file_node) not in self._documents:
            self._documents[id(file_node)] = MarkdownText(file_node.source.text)
        return self._documents[id(file_node)]

    @cached_property
    def _held_by_path(self) -> dict[Path, list[Node]]:
        """Each File node every practice holds, by the file's whole path, in the order the practices read, worked out
        once a link asks: a refresh of a file that writes no link asks for none (card 2f5349326f11)."""
        held: dict[Path, list[Node]] = {}
        for practice in self._practices:
            for node in practice.reading.in_graph.nodes(FILE_NODE_TYPE):
                held.setdefault(self._whole_path(node.source.root, node.source.file), []).append(node)
        return held

    def _whole_path(self, root: str, file: str) -> Path:
        """The whole path of file, named from root, resolved once a link pass."""
        key = (root, file)
        if key not in self._whole_paths:
            self._whole_paths[key] = whole_path(Path(root, file))
        return self._whole_paths[key]

    def _changed_names(self) -> set[str]:
        """The names of the files the read read again or dropped, across every practice."""
        names: set[str] = set()
        for practice in self._practices:
            in_graph = practice.reading.in_graph
            names.update(node.name for node in in_graph.nodes_read_now() if node.type == FILE_NODE_TYPE)
            names.update(name for kind, name in in_graph.loading.forgotten_names if kind == FILE_NODE_TYPE)
        return names

    def _read_again(self, practice: PracticeGuidance) -> set[int] | None:
        """The identities of the nodes of practice this read read again; none when it read the whole practice."""
        in_graph = practice.reading.in_graph
        read_now = in_graph.nodes_read_now()
        return None if len(read_now) == len(in_graph.nodes()) else {id(node) for node in read_now}

    def _linking(self, practice: PracticeGuidance, changed: set[str], read_again: set[int] | None) -> list[Node]:
        """The File nodes of practice this read links: every one on a whole read of it; on a refresh, those it read
        again (read_again), those that lost an edge to a node it dropped, and those whose text names a changed file."""
        in_graph = practice.reading.in_graph
        files = in_graph.nodes(FILE_NODE_TYPE)
        if read_again is None:
            return files
        unlinked = in_graph.loading.unlinked_files
        return [node for node in files if id(node) in read_again or node.source.file in unlinked or _names_any(node.source.text, changed)]


def _named_from(node: Node, target: Node) -> str:
    """target's file, named from the root node's file is named from."""
    path = _path_of(target)
    root = whole_path(node.source.root)
    return path.relative_to(root).as_posix() if path.is_relative_to(root) else target.source.file


def _path_of(node: Node) -> Path:
    """The whole path of the file a File node stands for."""
    return whole_path(Path(node.source.root, node.source.file))


def _names_any(text: str, names: set[str]) -> bool:
    """Whether text names one of names, file names, anywhere."""
    return any(name in text for name in names)
