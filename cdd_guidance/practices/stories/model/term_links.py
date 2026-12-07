"""TermLinks. The domain terms the steps of the Stories graph link to the domain model, as edges to the model's nodes;
and ModelHeadings, which follows a step's links to the nodes a model practice read from the headings they name."""

from __future__ import annotations

import posixpath
import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterator, NamedTuple

from harness.graph.edge import EdgeFacts
from harness.markdown.markdown import MarkdownText

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# A term linked to a heading of a model document, `[Cart](../.context/domain-model.md#cart-aggregate-root-entity)`, and
# the words written after it up to the next link, where the example of that term is named (`++Tiny Tales++`).
_TERM_LINK = re.compile(r"\[(?P<term>[^\]\n]+)\]\((?P<file>[^)\s#]+\.md)#(?P<anchor>[^)\s]+)\)(?P<after>[^\[\n]*)")
# The fact a ``names`` edge keeps: each term, as the link writes it, the step names the class by, as a page that shows the
# step, such as the story explorer, finds the term in the step's words.
NAMED_TERMS = "terms"
# The fact a class's ``demonstratedThrough`` edge to an example keeps when the example's table links it: each heading
# of the table whose link names the class, as its words are read, its group heading or a column header.
HEADINGS_FACT = "headings"
# A domain term a story's notes link, underlined, `++[Cart](../.context/domain-model.md#cart-entity)++`.
_NOTED_TERM = re.compile(r"\+\+\[([^\]\n]+)\]\(([^)\n]*)\)\+\+")
# What stands between a linked term and the example named after it: the underline marks around each, and spaces.
_BEFORE_EXAMPLE = "+ "
# Where a name written in code breaks into words: at an underscore, and before a capital that follows a small letter.
_WORD_BREAK = re.compile(r"_+|(?<=[a-z0-9])(?=[A-Z])")


def term_targets(notes: str) -> dict[str, str]:
    """The target each domain term a story's notes link names, by the term, as written
    (``../.context/domain-model.md#cart-entity``): what a story is read with, from whichever format holds its notes, so
    a step that names the term underlined is written with the same link."""
    return {label.strip(): target for label, target in _NOTED_TERM.findall(notes)}


def written_by(step: "Node") -> str:
    """What a step writes its domain terms in: its words with the links they carry (``written_text``), which every
    step saves with the graph; its name for a step read with none. Never the lines around it, which may hold the steps
    after it."""
    return step.get_fact("written_text") or step.name


def examples_named_after_links(written: str, examples: list["Node"]) -> list["Node"]:
    """The examples among examples that written names straight after a domain term it links to a model heading, in
    the order it links them: the example a step shows of the class its link names. Words that spell an example's name
    with no link before them name none."""
    return [example for found in _TERM_LINK.finditer(written) for example in _named_after(found.group("after"), examples)]


def _named_after(after: str, examples: list["Node"]) -> list["Node"]:
    """The examples among examples whose name is written straight after a linked term, as words or as the name code
    gives it (``paid order`` for ``paid_order`` or ``paidOrder``), ending where a word ends, so ``paid order 10`` does
    not name ``paid order 1``."""
    spoken = lambda name: _WORD_BREAK.sub(" ", name).casefold()  # noqa: E731
    words = spoken(after.lstrip(_BEFORE_EXAMPLE))
    return [example for example in examples if re.match(rf"{re.escape(spoken(example.name))}(?!\w)", words)]


class TermLink(NamedTuple):
    """One domain term a step links to a heading of a model document: the term as the link writes it, the document,
    the heading's anchor, and the words written after the link."""

    term: str
    document: Path
    anchor: str
    after: str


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

    def links_of(self, step: "Node") -> Iterator[TermLink]:
        """Each domain term step links to a heading of a model document, in the order it writes them."""
        return self.links_in(step, written_by(step))

    def links_in(self, node: "Node", written: str) -> Iterator[TermLink]:
        """Each domain term written, text of node's file, links to a heading of a model document, in its order."""
        for found in _TERM_LINK.finditer(written):
            yield TermLink(found.group("term"), self._target(node, found.group("file")), found.group("anchor"), found.group("after"))

    def nodes_at(self, link: TermLink) -> list["Node"]:
        """The model's nodes read from the heading the link names; none when its document has no such heading, or the
        model read no node from it."""
        text = self._document(link.document)
        lines = text.anchored_lines(link.anchor) if text is not None else None
        if lines is None:
            return []
        return [node for node in self.nodes_in(link.document) if node.source.start_line == lines[0]]

    def nodes_in(self, document: Path) -> list["Node"]:
        """Every node the model read from document."""
        return self._nodes_by_file.get(document, [])

    def _target(self, node: "Node", linked_file: str) -> Path:
        """The file a link in node's file names, the link's path taken from the folder of that file."""
        folder = posixpath.dirname(node.source.file or "")
        return (self._stories_root / posixpath.normpath(posixpath.join(folder, linked_file))).resolve()

    def _document(self, document: Path) -> MarkdownText | None:
        """The model document at document, read once; none when it is not there."""
        if document not in self._heading_lines:
            self._heading_lines[document] = MarkdownText(document.read_text(encoding="utf-8")) if document.is_file() else None
        return self._heading_lines[document]

    @cached_property
    def _nodes_by_file(self) -> dict[Path, list["Node"]]:
        """The model's nodes by the file each was read from."""
        root = Path(self._model.in_graph.source_root).resolve()
        by_file: dict[Path, list["Node"]] = {}
        for node in self._model.in_graph.nodes():
            if node.source is not None and node.source.file:
                by_file.setdefault((root / node.source.file).resolve(), []).append(node)
        return by_file


class TermLinks:
    """The edges from the steps of the Stories practice to the domain model: a step ``names`` the class each of its
    links names (*ModelHeadings*), keeping on the edge each term it names the class by (``terms``),
    which is ``namedBy`` the step, and an example written straight after a linked term ``demonstrates`` that class, of
    the examples its own story file holds. A row of an examples table ``demonstrates`` the class each link of its
    table's group heading or of a column header names, and the class's ``demonstratedThrough`` edge to the row keeps
    those headings (``headings``): the row follows the heading's own link, never its words."""

    def __init__(self, tree: StoryTree, model: PracticeReading) -> None:
        self.tree = tree
        self.graph = tree.stories.graph
        self.headings = ModelHeadings(Path(tree.stories.in_graph.source_root), model)

    def link(self) -> None:
        for step in self.tree.every_step():
            self._link_step(step)
        for example in self.tree.examples():
            self._link_row(example)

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
        examples = self._examples_by_file.get(step.source.file, [])
        for link in self.headings.links_of(step):
            for named in self.headings.nodes_at(link):
                self.graph.edges.relate("names", step, named, {NAMED_TERMS: [link.term.strip()]})
                self.graph.edges.relate("namedBy", named, step)
                for example in _named_after(link.after, examples):
                    self._demonstrate(example, named)

    @cached_property
    def _examples_by_file(self) -> dict[str, list["Node"]]:
        """The examples of the Stories graph by the story file each is recorded for, read once."""
        return self.tree.examples_by_file()
