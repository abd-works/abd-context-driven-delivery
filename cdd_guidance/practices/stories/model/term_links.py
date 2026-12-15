"""TermLinks. The domain terms the steps of the Stories graph link to the domain model, as edges to the model's nodes;
and ModelHeadings, which follows a step's links to the nodes a model practice read from the headings they name."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import TYPE_CHECKING, Iterator, NamedTuple

from harness.graph.file_lines import long_path, text_at
from harness.graph.edge import EdgeFacts
from harness.graph.node_links import JoinedLinks
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.example_links import EXAMPLE_LINK, ExampleLinks, written_by

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.relinked_steps import RelinkedSteps
    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# A term linked to a heading of a model document, `[Cart](../.context/domain-model.md#cart-aggregate-root-entity)`, and
# the example of that term written straight after it as a link to the example's path (`++[Tiny Tales](#shop/browse/list-books/tiny-tales)++`),
# with only underline marks and spaces between.
_TERM_LINK = re.compile(r"\[(?P<term>[^\]\n]+)\]\((?P<file>[^)\s#]+\.md)#(?P<anchor>[^)\s]+)\)" + rf"(?:[+ ]*{EXAMPLE_LINK.pattern})?")
# The fact a ``names`` edge keeps: each term, as the link writes it, the step names the class by, as a page that shows the
# step, such as the story explorer, finds the term in the step's words.
NAMED_TERMS = "terms"
# The fact a class's ``demonstratedThrough`` edge to an example keeps when the example's table links it: each heading
# of the table whose link names the class, as its words are read, its group heading or a column header.
HEADINGS_FACT = "headings"
# A domain term a story's notes link, underlined, `++[Cart](../.context/domain-model.md#cart-entity)++`.
_NOTED_TERM = re.compile(r"\+\+\[([^\]\n]+)\]\(([^)\n]*)\)\+\+")


def term_targets(notes: str) -> dict[str, str]:
    """The target each domain term a story's notes link names, by the term, as written
    (``../.context/domain-model.md#cart-entity``): what a story is read with, from whichever format holds its notes, so
    a step that names the term underlined is written with the same link."""
    return {label.strip(): target for label, target in _NOTED_TERM.findall(notes)}


def documents_linked_in(scenarios_file: Path) -> list[Path]:
    """The model documents the links of scenarios_file lead to, each once, in the order it first links them."""
    written = text_at(scenarios_file)
    return list(dict.fromkeys((scenarios_file.parent / found.group("file")).resolve() for found in _TERM_LINK.finditer(written)))


class TermLink(NamedTuple):
    """One domain term a step links to a heading of a model document: the term as the link writes it, the document,
    the heading's anchor, and the path of the example linked straight after it; empty when none is."""

    term: str
    document: Path
    anchor: str
    example: str


class ModelHeadings:
    """The nodes one model practice read from its documents, found by the links a step writes to their headings. A link
    is followed to the node its target names: the model document at the link's path, taken from the step's own file,
    and the node read from the heading with the link's anchor. A term is never matched to a class by its name, so a
    class of the same name in another document, or in code, is not found. Each link is read from the step's name and
    the lines of its file, which any process holding the graph can read."""

    def __init__(self, stories_root: Path, model: PracticeReading) -> None:
        self._stories_root = stories_root.resolve()
        self._model = model
        self._heading_lines: dict[Path, MarkdownText | None] = {}
        # Each document a link names, by the folder of the file that writes it and the path the link writes.
        self._targets: dict[tuple[str, str], Path] = {}
        # The nodes the model read from each document a link named, by the document's whole path.
        self._read_from: dict[Path, list["Node"]] = {}

    def links_of(self, step: "Node") -> Iterator[TermLink]:
        """Each domain term step links to a heading of a model document, in the order it writes them."""
        return self.links_in(step, written_by(step))

    def links_in(self, node: "Node", written: str) -> Iterator[TermLink]:
        """Each domain term written, text of node's file, links to a heading of a model document, in its order."""
        return self.links_written_in(node.source.file or "", written)

    def links_written_in(self, file: str, written: str) -> Iterator[TermLink]:
        """Each link written, text of the file at file named from the stories root, makes to a heading of a document,
        in its order."""
        for found in _TERM_LINK.finditer(written):
            yield TermLink(found.group("term"), self._target(file, found.group("file")), found.group("anchor"), found.group("path") or "")

    def nodes_at(self, link: TermLink) -> list["Node"]:
        """The model's nodes read from the heading the link names; none when its document has no such heading, or the
        model read no node from it."""
        text = self._document(link.document)
        lines = text.anchored_lines(link.anchor) if text is not None else None
        if lines is None:
            return []
        return [node for node in self.nodes_in(link.document) if node.source.start_line == lines[0]]

    def nodes_in(self, document: Path) -> list["Node"]:
        """Every node the model read from document, each type's in the order the model holds its types: found by the
        file, never by walking every node the model holds, which took most of half a second of a validate after one step
        of a scenarios file was reworded (card 3f1a7a65122c)."""
        if document not in self._read_from:
            self._read_from[document] = self._read_from_now(document)
        return self._read_from[document]

    def _read_from_now(self, document: Path) -> list["Node"]:
        in_graph = self._model.in_graph
        root = Path(in_graph.source_root).resolve()
        if not document.is_relative_to(root):
            return []
        file = document.relative_to(root).as_posix()
        types = {kind: place for place, kind in enumerate(in_graph.node_types)}
        found = [node for node in in_graph.naming_lines_of(file) if node.source is not None and node.source.file == file]
        return sorted(found, key=lambda node: types.get(node.type, len(types)))

    def _target(self, file: str, linked_file: str) -> Path:
        """The file a link in file names, the link's path taken from the folder of that file."""
        folder = posixpath.dirname(file)
        key = (folder, linked_file)
        if key not in self._targets:
            self._targets[key] = (self._stories_root / posixpath.normpath(posixpath.join(folder, linked_file))).resolve()
        return self._targets[key]

    def _document(self, document: Path) -> MarkdownText | None:
        """The model document at document, read once; none when it is not there."""
        if document not in self._heading_lines:
            self._heading_lines[document] = MarkdownText(text_at(document)) if long_path(document).is_file() else None
        return self._heading_lines[document]


class ModelLinks(JoinedLinks):
    """*ModelLinks* are the links a step, or the table of an example, writes to the headings of classes in a model
    document. One whose heading writes no class any more, as once the class was removed, joins the node to nothing: it is
    held as it is written, `../.context/domain-model.md#cart-entity`, so it can be taken out, or led to another class."""

    def held_by(self, node: PersistentNode) -> list[str]:
        return [*super().held_by(node), *self._leading_nowhere(node._graph_node)]

    def _leading_nowhere(self, node: "Node") -> list[str]:
        """The target of each link node writes to a heading no model practice read a class from."""
        reading = node.practice.reading
        models = [ModelHeadings(Path(reading.in_graph.source_root), model) for model in (reading.domain_model, reading.object_model) if model is not None]
        tables = node.get_fact("heading_links") if node.has_fact("heading_links") else {}
        written = "\n".join([written_by(node), *(link for links in (tables or {}).values() for link in links)])
        return [
            f"{found.group('file')}#{found.group('anchor')}"
            for found in _TERM_LINK.finditer(written)
            if not any(headings.nodes_at(link) for headings in models for link in headings.links_in(node, found.group()))
        ]


class TermLinks:
    """The edges from the steps of the Stories practice to the domain model: a step ``names`` the class each of its
    links names (*ModelHeadings*), keeping on the edge each term it names the class by (``terms``), which is
    ``namedBy`` the step, and an example linked by its path straight after a linked term
    (``[Book](domain-model.md#book) [Grand Atlas](#sell-books/stock-books/stock-book/grand-atlas)``) ``demonstrates`` that class. A row of an examples
    table ``demonstrates`` the class its table is the examples of, the class its group heading links, else the class its
    first column's header links, and the class's ``demonstratedThrough`` edge to the row keeps that heading
    (``headings``): the row follows the heading's own link, never its words, and a link in another column's header makes
    no row an example of its class."""

    def __init__(self, tree: StoryTree, model: PracticeReading, relinked: RelinkedSteps) -> None:
        self.tree = tree
        self.graph = tree.stories.graph
        self.headings = ModelHeadings(Path(tree.stories.in_graph.source_root), model)
        self.examples = ExampleLinks(tree)
        self.relinked = relinked

    def link(self) -> None:
        """Link every step and example on a whole read, and on a refresh those whose links lead to a document it read
        again (*RelinkedSteps*); every other one keeps the links the graph holds."""
        headings = [self.headings]
        for step in self.tree.every_step():
            if self.relinked.links_terms_of(step, headings, lambda: self.headings.links_of(step)):
                self._link_step(step)
        for example in self.tree.examples():
            if self.relinked.links_terms_of(example, headings, lambda: self._row_links(example)):
                self._link_row(example)

    def link_again(self, nodes: list["Node"]) -> None:
        """Link each of nodes, a step or an example whose lines an edit just wrote and whose links were let go."""
        for node in nodes:
            if node.type == "Example":
                self._link_row(node)
            else:
                self._link_step(node)

    def _row_links(self, example: "Node") -> Iterator[TermLink]:
        """Each link the headings of example's table write."""
        for written in (example.get_fact("heading_links") or {}).values():
            yield from self.headings.links_in(example, "\n".join(written))

    def _link_row(self, example: "Node") -> None:
        """The edges from example to each class a heading of its table links: its group heading or a column header."""
        for heading, written in (example.get_fact("heading_links") or {}).items():
            for link in self.headings.links_in(example, "\n".join(written)):
                for named in self.headings.nodes_at(link):
                    self._demonstrate(example, named, {HEADINGS_FACT: [heading]})

    def _demonstrate(self, example: "Node", named: "Node", facts: EdgeFacts | None = None) -> None:
        self.graph.edges.group("demonstrates", example, named)
        self.graph.edges.relate("demonstratedThrough", named, example, facts)

    def _link_step(self, step: "Node") -> None:
        for link in self.headings.links_of(step):
            for named in self.headings.nodes_at(link):
                self.graph.edges.relate("names", step, named, {NAMED_TERMS: [link.term.strip()]})
                self.graph.edges.relate("namedBy", named, step)
                for example in self.examples.at_path(link.example):
                    self._demonstrate(example, named)
