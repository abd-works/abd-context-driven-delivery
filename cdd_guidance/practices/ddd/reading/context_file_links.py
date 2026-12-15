"""The links a bounded context's own file writes to the aggregates it holds, kept true through every edit of the domain
model they open: an aggregate added, moved, renamed or removed, or one whose heading's number another's change moved."""

from __future__ import annotations

import posixpath
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, NamedTuple

from harness.graph.document_links import DocumentLinks
from harness.graph.node_lines import NodeLines
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.ddd.model.nodes import AggregateLink, ContextFile

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.reading.graph_reading import DddReading

# The file that marks a folder as a bounded context and names, as links, the aggregates the context holds.
_MARKER = ".context/bounded-context.md"


class _Heading(NamedTuple):
    """An aggregate's heading in the domain model: its words, and the anchor a link names it by, which is numbered when
    another heading before it has its words."""

    words: str
    anchor: str


class ContextFileLinks:
    """The own files of the bounded contexts whose aggregates one domain model document heads, each naming its
    aggregates as links to their headings there. A read places an aggregate under the context whose file links it, so a
    file left linking an aggregate moved away would put it back under the context it left, and one left linking a
    heading renamed would leave the aggregate under no context. A file that names no aggregate by a link leaves the
    document's headings to decide, and is not written."""

    def __init__(self, reading: DddReading, document: str) -> None:
        self._reading = reading
        self._document = _posix(document)
        self._linking = [linking for node in reading.in_graph.nodes("BoundedContext") if (linking := self._linking_context(node)) is not None]

    @property
    def files(self) -> list[Path]:
        """Each context's own file an edit of the document may write."""
        return [linking.path for linking in self._linking]

    @contextmanager
    def kept(self) -> Iterator[None]:
        """Run an edit of the document, then write each context's file so it links the aggregates it linked, at the
        headings they now have, and those the edit put under the context, and links none the edit took from it. Each
        link is followed by the aggregate it opens on the knowledge graph, never by its words, so two aggregates of one
        name keep their own links."""
        if not self._linking:
            yield
            return
        headings = self._headings()
        for linking in self._linking:
            linking.opened_before(headings, self._aggregates_under(linking.context))
        yield
        after = self._headings()
        written = [linking.written(after, self._aggregates_under(linking.context)) for linking in self._linking]
        if any(written) or [heading for _node, heading in after.values()] != [heading for _node, heading in headings.values()]:
            self._links_drawn_again()

    def _links_drawn_again(self) -> None:
        """Have the knowledge graph hold the links each context's file now writes, as a read of the file gives them."""
        graph = self._reading.graph
        # A File node's text is read from disk, so a batch of edits holding its writes writes them first.
        graph.file_texts.write_held()
        links = DocumentLinks(graph, list(graph.practices.opened.values()))
        for linking in self._linking:
            node = self._reading.in_graph.file_node(linking.context.source.file)
            if node is not None:
                links.drawn_again(node)

    def _linking_context(self, node: Node) -> _LinkingContext | None:
        """node, a bounded context, when its own file links aggregates."""
        if node.source is None or not PurePosixPath(_posix(node.source.file)).as_posix().endswith(_MARKER):
            return None
        linking = _LinkingContext(self._reading, node, self._document)
        return linking if linking.links else None

    def _headings(self) -> dict[int, tuple[Node, _Heading]]:
        """Each aggregate the document heads, with its heading there as the document now writes it, by its identity."""
        lines = self._reading.graph.file_texts.of(self._reading.root / self._document)
        sections = {section.start_line: section.anchor for section in MarkdownText("".join(lines)).sections()}
        found: dict[int, tuple[Node, _Heading]] = {}
        for node in self._reading.in_graph.nodes("Aggregate"):
            line = next((place.line for place in node.places.values() if _posix(place.file) == self._document), None)
            if line in sections:
                found[id(node)] = (node, _Heading(lines[line - 1].lstrip("#").strip(), sections[line]))
        return found

    def _aggregates_under(self, context: Node) -> list[Node]:
        return [child for child in self._reading.in_graph.edge_index.direct_children(context) if child.type == "Aggregate"]


class _LinkingContext:
    """One bounded context with a file of its own that links aggregates: what each link opened before the edit."""

    def __init__(self, reading: DddReading, context: Node, document: str) -> None:
        self.context = context
        self.path = Path(reading.root) / context.source.file
        self._texts = reading.graph.file_texts
        self._document = document
        self._folder = posixpath.dirname(_posix(context.source.file))
        self.links = ContextFile("".join(self._texts.of(self.path))).aggregate_links
        # Each link to a heading of the document, with the aggregate it opened and the words of its heading.
        self._opened: list[tuple[AggregateLink, Node, str]] = []
        # The aggregates the context held, by identity, each kept so its identity stays its own.
        self._held: dict[int, Node] = {}

    def opened_before(self, headings: dict[int, tuple[Node, _Heading]], held: list[Node]) -> None:
        """Keep the aggregate each link of the file opens, and the aggregates the context holds, before the edit."""
        self._held = {id(node): node for node in held}
        at_anchor = {heading.anchor: (node, heading.words) for node, heading in headings.values()}
        self._opened = [(link, *at_anchor[link.anchor]) for link in self.links if self._opens_document(link) and link.anchor in at_anchor]

    def written(self, headings: dict[int, tuple[Node, _Heading]], held: list[Node]) -> bool:
        """Write the file as its links now are, and say whether a line of it changed: each where the aggregate it opened
        is headed now, one to an aggregate the edit took from the context or the domain taken out, and each aggregate the
        edit put under the context linked just after the last link the file kept, in the document's order."""
        lines = self._texts.of(self.path)
        under, gone, linked = {id(node) for node in held}, [], set()
        for link, node, words in self._opened:
            if id(node) not in headings or (id(node) in self._held and id(node) not in under):
                gone.append(link.line)
                continue
            linked.add(id(node))
            lines[link.line - 1] = _link_written(lines[link.line - 1], link, words, headings[id(node)][1])
        put = [headings[id(node)][1] for node in held if id(node) not in self._held and id(node) not in linked and id(node) in headings]
        return self._rewritten(self._with_links(lines, gone, put))

    def _with_links(self, lines: list[str], gone: list[int], put: list[_Heading]) -> list[str]:
        """lines without the links on the lines gone, with one to each heading in put."""
        kept = [link.line for link, *_ in self._opened if link.line not in gone]
        at = max(kept) if kept else self._last_link_above(gone, len(lines))
        at -= sum(1 for number in gone if number <= at)
        ending = self._texts.new_line(self.path)
        added = [f"- [{heading.words}]({self._link_file}#{heading.anchor}){ending}" for heading in put]
        left = [line for number, line in enumerate(lines, start=1) if number not in gone]
        if added and at and not left[at - 1].endswith(("\n", "\r")):
            # A file whose last line has no ending gets one before the links put after it.
            left[at - 1] += ending
        return [*left[:at], *added, *left[at:]]

    def _last_link_above(self, gone: list[int], last: int) -> int:
        """The line just after which new links go when no link to the document is kept: where the first link taken out
        was, else after the last line naming an aggregate, else the file's end."""
        if gone:
            return min(gone) - 1
        return max((link.line for link in self.links), default=last)

    def _rewritten(self, lines: list[str]) -> bool:
        if lines == self._texts.of(self.path):
            return False
        NodeLines(self.context, self._texts).rewrite_file("".join(lines))
        # The context is read from the whole of its file, so it spans each line the links added.
        written = ContextFile("".join(self._texts.of(self.path)))
        self.context.source.end_line = written.line_count
        if hasattr(self.context, "aggregate_links"):
            self.context.context_file_lines, self.context.aggregate_links = written.line_count, written.aggregate_links
        return True

    def _opens_document(self, link: AggregateLink) -> bool:
        return posixpath.normpath(posixpath.join(self._folder, link.file)) == posixpath.normpath(self._document)

    @property
    def _link_file(self) -> str:
        """The document as the context's file writes its path in a link: as a link to it already writes it, else its
        path from the file's folder."""
        return next((link.file for link in self.links if self._opens_document(link)), None) or posixpath.relpath(self._document, self._folder)


def _link_written(line: str, link: AggregateLink, words: str, heading: _Heading) -> str:
    """line, which writes link, opening heading; its words follow the heading's when they were the heading's before."""
    named = heading.words if link.name == words else link.name
    return line.replace(f"[{link.name}]({link.file}#{link.anchor})", f"[{named}]({link.file}#{heading.anchor})", 1)


def _posix(file: str) -> str:
    return file.replace("\\", "/")
