"""The links a bounded context's own file writes to the aggregates it holds, kept true once an edit of a domain model
puts an aggregate under the context or takes one from it."""

from __future__ import annotations

import posixpath
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines
from harness.markdown.markdown import heading_anchor

from cdd_guidance.practices.ddd.model.nodes import AggregateLink, ContextFile

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.ddd.reading.graph_reading import DddReading

# The file that marks a folder as a bounded context and names, as links, the aggregates the context holds.
_MARKER = ".context/bounded-context.md"


class ContextFileLinks:
    """The own files of the bounded contexts one domain model document heads, each naming its aggregates as links to
    their headings in that document. A read places an aggregate under the context whose file links it, so a file left
    linking an aggregate moved away would put it back under the context it left. A file that names no aggregate by a
    link leaves the document's headings to decide, and is not written."""

    def __init__(self, reading: DddReading, document: str) -> None:
        self._reading = reading
        self._document = document

    def written(self, before: dict[str, list[str]], after: dict[str, list[str]]) -> None:
        """Write the file of each context whose aggregates, by the path it is headed at, the edit changed from before
        to after, so it links each aggregate the document now heads under it and no other."""
        for path in dict.fromkeys([*before, *after]):
            if before.get(path) != after.get(path):
                self._context_written(path, after.get(path, []))

    def _context_written(self, path: str, names: list[str]) -> None:
        """Write the file of the context at path, when it has one that links aggregates, linking names, in the
        document's order, in place of the links it wrote to the document's headings."""
        context = self._own_file_context(path)
        if context is None:
            return
        file = Path(self._reading.root) / context.source.file
        texts = self._reading.graph.file_texts
        held = texts.of(file)
        links = ContextFile("".join(held)).aggregate_links
        if not links:
            return
        lines = _LinksRewritten(held, self._opening_document(context.source.file, links), texts.new_line(file)).naming(names, self._link_file(context.source.file, links))
        if lines == held:
            return
        NodeLines(context, texts).rewrite_file("".join(lines))
        # The context is read from the whole of its file, so it spans each line the links added.
        written = ContextFile("".join(texts.of(file)))
        context.source.end_line = written.line_count
        if hasattr(context, "aggregate_links"):
            context.context_file_lines, context.aggregate_links = written.line_count, written.aggregate_links

    def _own_file_context(self, path: str) -> Node | None:
        """The bounded context at path read from a folder its own file marks; none for one only a document heads."""
        found = (each for each in self._reading.in_graph.nodes_at_path(path) if each.type == "BoundedContext")
        return next((each for each in found if each.source is not None and PurePosixPath(each.source.file.replace("\\", "/")).as_posix().endswith(_MARKER)), None)

    def _opening_document(self, file: str, links: list[AggregateLink]) -> list[AggregateLink]:
        """The links of the context's file, at file, that open a heading of the document."""
        folder = posixpath.dirname(file.replace("\\", "/"))
        return [link for link in links if posixpath.normpath(posixpath.join(folder, link.file)) == posixpath.normpath(self._document)]

    def _link_file(self, file: str, links: list[AggregateLink]) -> str:
        """The document as the context's file, at file, writes its path in a link: as a link to it already writes it,
        else its path from the file's folder."""
        opening = self._opening_document(file, links)
        if opening:
            return opening[0].file
        return posixpath.relpath(self._document, posixpath.dirname(file.replace("\\", "/")))


class _LinksRewritten:
    """The lines of a context's file, each with its line ending, with its links to one document's headings written
    again."""

    def __init__(self, held: list[str], opening: list[AggregateLink], ending: str) -> None:
        self._held = held
        self._opening = opening
        self._ending = ending

    def naming(self, names: list[str], link_file: str) -> list[str]:
        """The lines linking exactly names, each to its heading in the document link_file names: a link already written
        to an aggregate still named stays as it was written, one to an aggregate no longer named is taken out, and each
        aggregate not yet linked is linked just after the last link the file kept, in the order of names."""
        anchors = {heading_anchor(name): name for name in names}
        gone = {link.line for link in self._opening if link.anchor not in anchors}
        linked = {link.anchor for link in self._opening if link.anchor in anchors}
        added = [f"- [{name}]({link_file}#{anchor}){self._ending}" for anchor, name in anchors.items() if anchor not in linked]
        kept_lines = [link.line for link in self._opening if link.line not in gone]
        at = max(kept_lines) if kept_lines else self._last_link_above(gone)
        lines = [line for number, line in enumerate(self._held, start=1) if number not in gone]
        at -= sum(1 for number in gone if number <= at)
        if added and at and not lines[at - 1].endswith(("\n", "\r")):
            # A file whose last line has no ending gets one before the links put after it.
            lines[at - 1] += self._ending
        return [*lines[:at], *added, *lines[at:]]

    def _last_link_above(self, gone: set[int]) -> int:
        """The line just after which new links go when no link to the document is kept: where the first link taken out
        was, else after the last line naming an aggregate, else the file's end."""
        if gone:
            return min(gone) - 1
        named = [number for number, line in enumerate(self._held, start=1) if ContextFile(line).aggregate_links]
        return max(named) if named else len(self._held)
