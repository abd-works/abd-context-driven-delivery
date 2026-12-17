"""TermLinks. The domain terms the steps of the Stories graph link to the domain model, as edges to the model's nodes;
and ModelHeadings, which follows a step's links to the nodes a model practice read from the headings they name."""

from __future__ import annotations

import os
import posixpath
import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator, NamedTuple

from harness.graph.file_lines import long_path, text_at
from harness.graph.edge import EdgeFacts
from harness.graph.location import Location
from harness.graph.node_links import JoinedLinks, LinkText
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.stories.model.example_links import EXAMPLE_LINK, ExampleLinks, written_by
from cdd_guidance.practices.stories.model.step_terms import TermNotInStep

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


def _places_of(node: "Node") -> Iterator[Location]:
    """Each place node is written: its own source, then each other file that writes it, such as the card of a class its
    code declares (``written_at``)."""
    if node.source is not None and node.source.file:
        yield Location(node.source.file, node.source.start_line, node.source.end_line)
        yield from node.other_places


def _place_in(node: "Node", file: str) -> Location | None:
    """Where file writes node; none when it does not."""
    return next((place for place in _places_of(node) if place.file == file), None)


def _place_in_document(node: "Node") -> Location | None:
    """Where a model document writes node; none when only code writes it."""
    return next((place for place in _places_of(node) if place.file.endswith(".md")), None)


def is_written_under_a_heading(node: "Node") -> bool:
    """Whether a model document writes node, so a link can name its heading there; not a class only code writes."""
    return _place_in_document(node) is not None


def documents_linked_in(scenarios_file: Path) -> list[Path]:
    """The model documents the links of scenarios_file lead to, each once, in the order it first links them."""
    written = text_at(scenarios_file)
    return list(dict.fromkeys((scenarios_file.parent / found.group("file")).resolve() for found in _TERM_LINK.finditer(written)))


def heading_target(node: "Node", named: "Node") -> str:
    """The target a link in node's file writes to named, a node a model document writes under a heading of its own:
    the document, from the folder of node's file, and the anchor of named's heading there
    (``../.context/domain-model.md#cart-entity``)."""
    place = _place_in_document(named)
    document = (Path(named.practice.reading.in_graph.source_root) / place.file).resolve()
    folder = (Path(node.practice.reading.in_graph.source_root) / node.source.file).resolve().parent
    section = next(each for each in MarkdownText(text_at(document)).sections() if each.start_line == place.line)
    return f"{Path(os.path.relpath(document, folder)).as_posix()}#{section.anchor}"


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
        return self.nodes_at_each([link])

    def nodes_at_each(self, links: Iterable[TermLink]) -> list["Node"]:
        """The model's nodes read from each heading links name, in the order of the links: each document's nodes are
        placed by the line they start on once for all its links, where a realization links each of its many headings and
        looking for each one's nodes among all the document's took a quarter of a second for 150 (issue #205)."""
        by_line: dict[Path, dict[int, list["Node"]]] = {}
        found: list["Node"] = []
        for link in links:
            text = self._document(link.document)
            lines = text.anchored_lines(link.anchor) if text is not None else None
            if lines is None:
                continue
            if link.document not in by_line:
                by_line[link.document] = self._nodes_by_line(link.document)
            found.extend(by_line[link.document].get(lines[0], []))
        return found

    def _nodes_by_line(self, document: Path) -> dict[int, list["Node"]]:
        """The nodes document writes, by the line each starts on there, in the order ``nodes_in`` gives them."""
        file = self._file_in_model(document)
        placed: dict[int, list["Node"]] = {}
        for node in self.nodes_in(document):
            placed.setdefault(_place_in(node, file).line, []).append(node)
        return placed

    def nodes_in(self, document: Path) -> list["Node"]:
        """Every node document writes, each type's in the order the model holds its types, a class whose code the model
        reads too among them, which keeps its code as its source and the document as another place: found by the
        file, never by walking every node the model holds, which took most of half a second of a validate after one step
        of a scenarios file was reworded (card 3f1a7a65122c)."""
        if document not in self._read_from:
            self._read_from[document] = self._read_from_now(document)
        return self._read_from[document]

    def _read_from_now(self, document: Path) -> list["Node"]:
        in_graph = self._model.in_graph
        file = self._file_in_model(document)
        if not file:
            return []
        types = {kind: place for place, kind in enumerate(in_graph.node_types)}
        found = [node for node in in_graph.naming_lines_of(file) if _place_in(node, file) is not None]
        return sorted(found, key=lambda node: types.get(node.type, len(types)))

    def _file_in_model(self, document: Path) -> str:
        """The document at document as the model's nodes name it, from the model's root; empty outside that root."""
        return document.relative_to(self._model_root).as_posix() if document.is_relative_to(self._model_root) else ""

    @cached_property
    def _model_root(self) -> Path:
        """The folder the model's nodes name their files from, worked out once, since every link asks."""
        return Path(self._model.in_graph.source_root).resolve()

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


class ModelLinkText(LinkText):
    """*ModelLinkText* is a link to a class as a caller writes it: by the class's path, as every link (*LinkText*), or by
    the model document that writes it and its heading there, `../.context/cart-model.md#cart`, alone or as a whole link,
    which tells two classes of one path apart."""

    def __init__(self, written: str) -> None:
        super().__init__(written)
        found = _TERM_LINK.fullmatch(self.written)
        if found is not None:
            self.words, self.path = found.group("term").strip(), f"{found.group('file')}#{found.group('anchor')}"

    @property
    def names_document(self) -> bool:
        return ".md#" in self.path

    def words_for(self, target: str) -> str:
        """The words of a step it links: its own, else the last name of the class's path, or of target's heading."""
        return self.words or (target.partition("#")[2] if self.names_document else self.path.rsplit("/", 1)[-1]).replace("-", " ")


class ModelLinks(JoinedLinks):
    """*ModelLinks* are the links a step, or the table of an example, writes to the headings of classes in a model
    document. One whose heading writes no class any more, as once the class was removed, joins the node to nothing: it is
    held as it is written, `../.context/domain-model.md#cart-entity`, so it can be taken out, or led to another class.
    A path that classes of two documents stand at, such as `session`, names none of them, so the document is asked for."""

    def held_by(self, node: PersistentNode) -> list[str]:
        return [*super().held_by(node), *(target for target, classes in self._targets_written(node._graph_node) if not classes)]

    def named_by(self, node: PersistentNode, written: str) -> str:
        link = ModelLinkText(written)
        led = self._classes_led_to(node._graph_node, link.path) if link.names_document else []
        return led[0].path if led else link.path

    def target_of(self, node: PersistentNode, path: str) -> "Node | None":
        link = ModelLinkText(path)
        if not link.names_document:
            return super().target_of(node, link.path)
        return next(iter(self._classes_led_to(node._graph_node, link.path)), None)

    def refused(self, node: PersistentNode, path: str) -> str:
        return super().refused(node, path) or self._refused_as_several([heading_target(node._graph_node, each) for each in self._classes_named(node._graph_node, path)])

    def target_put_in(self, node: "Node", written: str) -> str:
        """What a link in node's file names the class that written names by: the model document that writes it, from the
        file's folder, and the anchor of its heading there; empty when no model document writes one class there."""
        named = self._classes_named(node, written)
        return heading_target(node, named[0]) if len(named) == 1 else ""

    def target_taken_out(self, node: "Node", written: str) -> str:
        """The target of the link node writes to the class that written names, as its file writes it; refused
        (*TermNotInStep*) when it writes none, or links to two classes at that path."""
        path = ModelLinkText(written).path
        found = list(dict.fromkeys(target for target, classes in self._targets_written(node) if target == path or any(each.path == path for each in classes)))
        if len(found) != 1:
            raise TermNotInStep(self._refused_as_several(found) or f"it holds no link to {path}")
        return found[0]

    def _refused_as_several(self, targets: list[str]) -> str:
        if len(targets) < 2:
            return ""
        return f"{len(targets)} model documents write a class at that path: name the one you mean by its document, {' or '.join(targets)}"

    def _classes_named(self, node: "Node", written: str) -> list["Node"]:
        """The classes written names: the one its document writes there, or those at its path, of the domain model when
        it holds one, else of the object model."""
        link = ModelLinkText(written)
        if link.names_document:
            return self._classes_led_to(node, link.path)
        held = ([each for each in model.in_graph.nodes_at_path(link.path) if self._is_class_of_document(node, each)] for model in self._models(node))
        return next((classes for classes in held if classes), [])

    def _classes_led_to(self, node: "Node", target: str) -> list["Node"]:
        """Each class a link of node's file to target, a document and an anchor, leads to."""
        headings = [ModelHeadings(Path(node.practice.reading.in_graph.source_root), model) for model in self._models(node)]
        link = f"[class]({target})"
        return [each for model in headings for found in model.links_in(node, link) for each in model.nodes_at(found) if self._is_class_of_document(node, each)]

    def _targets_written(self, node: "Node") -> list[tuple[str, list["Node"]]]:
        """The target of each link node writes to a model document, and the classes it leads to."""
        tables = node.get_fact("heading_links") if node.has_fact("heading_links") else {}
        written = "\n".join([written_by(node), *(link for links in (tables or {}).values() for link in links)])
        targets = [f"{found.group('file')}#{found.group('anchor')}" for found in _TERM_LINK.finditer(written)]
        return [(target, self._classes_led_to(node, target)) for target in targets]

    def _is_class_of_document(self, node: "Node", found: "Node") -> bool:
        """Whether found is of a type the relation leads node to, written in a model document: a parameter or a method can
        stand at a class's path."""
        return is_written_under_a_heading(found) and found.is_one_of(self.types_for(node.schema, node.type))

    def _models(self, node: "Node") -> list["PracticeReading"]:
        reading = node.practice.reading
        return [model for model in (reading.domain_model, reading.object_model) if model is not None]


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
                for named in self._led_to(example, "demonstrates", link):
                    self._demonstrate(example, named, {HEADINGS_FACT: [heading]})

    def _led_to(self, node: "Node", relation: str, link: TermLink) -> list["Node"]:
        """The nodes read from the heading link names that relation may lead node to, as its schema says: the class a
        card's heading writes, never a rule or a responsibility its practice reads at the same line."""
        types = node.schema.linked_types(node.type, relation)
        return [named for named in self.headings.nodes_at(link) if named.is_one_of(types)]

    def _demonstrate(self, example: "Node", named: "Node", facts: EdgeFacts | None = None) -> None:
        self.graph.edges.group("demonstrates", example, named)
        self.graph.edges.relate("demonstratedThrough", named, example, facts)

    def _link_step(self, step: "Node") -> None:
        for link in self.headings.links_of(step):
            for named in self._led_to(step, "names", link):
                self.graph.edges.relate("names", step, named, {NAMED_TERMS: [link.term.strip()]})
                self.graph.edges.relate("namedBy", named, step)
                for example in self.examples.at_path(link.example):
                    self._demonstrate(example, named)
