"""Markdown channel - the map's scope and its UxContext notes and invariants; it carries no screens, so a render
from a source that holds only screens leaves the context file already there as it is."""

from __future__ import annotations

from pathlib import Path
from typing import Any, List

from cdd_guidance.practices.ux.model.markdown.context_file import BULLET, INVARIANTS, NOTES, SCOPE, SECTION, TITLE, ContextFile
from cdd_guidance.practices.ux.model.nodes import UxContext
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.guidance.practice_formats import Written

_CONTEXT_FILE_NAME = "ux-context.md"


class MarkdownUxContext(UxContext):
    """*MarkdownUxContext* is the context of a map kept in its context file alone, as a project whose information
    architecture is kept in markdown keeps it. The knowledge graph places it on the whole file, as it does its map, and an
    edit of it writes the file once, only the lines of the notes and invariants it changes (``MarkdownUxMap.context_rewritten``)."""

    def span_lines(self, texts: Any, place: Any) -> NodeLines:
        """The whole file, which holds its notes and invariants and the text a person wrote around them."""
        return NodeLines(self._graph_node, texts, place)

    def _span_rendered(self, format: str, place: Any, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Make operation's edit on the context as the file reads, then write the file as it reads once edited; refused,
        naming the lines, when text that is no note or invariant would change (*ContextShapeNotKept*)."""
        texts = self.persisted_on.file_texts
        lines = self.span_lines_edited(texts, place, operation)
        adapter, held = self._formats_writing(format).adapter_class(format)(), lines.text
        read = adapter.parse("\n".join(held)).context
        self.span_edited(read, operation, arguments)
        ending = texts.new_line(Path(self._source_root) / self.change_file)
        with self.shape_kept_of(self.change_file):
            rewritten = adapter.context_rewritten(held, read.invariants, read.notes)
        lines.rewrite_file("".join(line + ending for line in rewritten))
        node = self._graph_node
        for whole in (node, node.practice.reading.in_graph.edge_index.direct_parent(node)):
            whole.place(Location(self.change_file, 1, len(rewritten)))
        return True


class MarkdownUxMap(UxMap):
    """Writes and reads the scope, then the invariants and notes as bullet lists under their own headings.

    A hand-written context file reads too: a list item under any other heading is a note, and a paragraph, a sub heading or
    a block of code is text, kept as it is (*ContextFile*).
    """

    document_suffixes = (".md",)
    context_type = MarkdownUxContext
    holds_screens = False
    holds_whole_map = False

    def reads_file(self, file: Path, text: str) -> bool:
        """The UX context file, ``ux-context.md``; any other markdown file is another document."""
        return file.name == _CONTEXT_FILE_NAME

    def parse(self, text: str, file: str = "") -> UxMap:
        """A new map of this format, read from a markdown context file."""
        ux_map = type(self).create()
        read = ContextFile(text.splitlines())
        ux_map.scope, ux_map.context.invariants, ux_map.context.notes = read.scope, read.invariants, read.notes
        return ux_map

    def render(self, canonical: UxMap, written: Written = Written()) -> str:
        """canonical's context: copied into a markdown map, which writes itself. The context file as it is now is
        written onto instead of replaced: every line a person wrote stays where it is, the invariants and notes the
        file lacks are added after the ones it holds, and the scope line says the scope canonical has. A source that
        holds no scope, invariant, or note, such as the drawing, leaves the file as it is. What the file holds is the map
        the knowledge graph holds of it (``Written.model_written_over``)."""
        context = self.copy_of(canonical)
        if not written.previous:
            return context.save()
        return context._written_onto(written.previous, written.model_written_over(self))

    def context_beside(self, map_file: Path) -> Path:
        """The context file of the map in map_file: ``ux-context.md`` in the ``.context`` folder beside it."""
        return map_file.parent / ".context" / _CONTEXT_FILE_NAME

    def scope_written(self, text: str, scope: str) -> str:
        """text, the context file's, with scope on its scope line, every other line kept."""
        context = type(self).create()
        context.scope = scope
        return "\n".join(context._with_scope(text.splitlines())) + "\n"

    def context_written(self, text: str, invariants: List[str], notes: List[str]) -> str:
        """text, that of a context file beside the map's own, with invariants as the items under its Invariants heading and
        notes as those under its Notes heading; every other line kept (``ContextFile.with_context_under_headings``)."""
        return "\n".join(ContextFile(text.splitlines()).with_context_under_headings(invariants, notes)) + "\n"

    def context_rewritten(self, lines: List[str], invariants: List[str], notes: List[str]) -> List[str]:
        """lines, those of a context file that is the map's one file, reading as invariants and notes, only the lines of
        those that differ written (``ContextFile.with_context``)."""
        return ContextFile(lines).with_context(invariants, notes)

    def _written_onto(self, previous: str, held: UxMap) -> str:
        """previous, the context file's text, with what this map holds and held, the map read from that text, lacks."""
        lines = previous.splitlines()
        if self.scope and self.scope != held.scope:
            lines = self._with_scope(lines)
        gained = [item for item in self.context.invariants if item not in held.context.invariants]
        lines = ContextFile(lines).with_bullets(INVARIANTS, gained)
        # A note a person wrote as a plain line is in the file already, though a list beside it makes the line text.
        known = [*held.context.notes, *held.context.invariants, *(line.strip() for line in lines)]
        lines = ContextFile(lines).with_bullets(NOTES, [item for item in self.context.notes if item not in known])
        return "\n".join(lines) + "\n"

    def _with_scope(self, lines: List[str]) -> List[str]:
        """lines with this map's scope on the scope line; with no such line, on a line of its own under the title; and
        with no scope line for a map that has none."""
        at = next((index for index, line in enumerate(lines) if line.strip().startswith(SCOPE)), -1)
        if not self.scope:
            return lines if at < 0 else [*lines[:at], *lines[at + 1:]]
        if at >= 0:
            return [*lines[:at], f"{SCOPE}{self.scope}", *lines[at + 1:]]
        under = next((index + 1 for index, line in enumerate(lines) if line.strip() == TITLE), 0)
        return [*lines[:under], "", f"{SCOPE}{self.scope}", *lines[under:]]

    def save(self) -> str:
        lines = [TITLE, ""]
        if self.scope:
            lines.extend([f"{SCOPE}{self.scope}", ""])
        lines.extend(self._section(INVARIANTS, self.context.invariants))
        lines.extend(self._section(NOTES, self.context.notes))
        return "\n".join(lines).rstrip() + "\n"

    def _section(self, heading: str, items: List[str]) -> List[str]:
        if not items:
            return []
        return [f"{SECTION}{heading}", *(f"{BULLET}{item}" for item in items), ""]
