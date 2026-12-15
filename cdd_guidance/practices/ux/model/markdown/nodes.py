"""Markdown channel - the map's scope and its UxContext notes and invariants; it carries no screens, so a render
from a source that holds only screens leaves the context file already there as it is."""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional

from cdd_guidance.practices.ux.model.nodes import UxContext
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.guidance.practice_formats import Written

_TITLE = "# UX context"
_CONTEXT_FILE_NAME = "ux-context.md"
_SCOPE = "Scope: "
_INVARIANTS = "Invariants"
_NOTES = "Notes"
_SECTION = "## "
_ITEM = "- "


class MarkdownUxContext(UxContext):
    """*MarkdownUxContext* is the context of a map kept in its context file alone, as a project whose information
    architecture is kept in markdown keeps it. The knowledge graph places it on the whole file, as it does its map, and an
    edit of it writes the file once, only the lines of the notes and invariants it changes (``MarkdownUxMap.context_rewritten``)."""

    def span_lines(self, texts: Any, place: Any) -> NodeLines:
        """The whole file, whose every line but the title, the scope and the headings is one of its notes or invariants."""
        return NodeLines(self._graph_node, texts, place)

    def _span_rendered(self, format: str, place: Any, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Make operation's edit on the context as the file reads, then write the file as it reads once edited."""
        texts = self.persisted_on.file_texts
        lines = self.span_lines_edited(texts, place, operation)
        adapter, held = self._formats_writing(format).adapter_class(format)(), lines.text
        read = adapter.parse("\n".join(held)).context
        self.span_edited(read, operation, arguments)
        ending = texts.new_line(Path(self._source_root) / self.change_file)
        rewritten = adapter.context_rewritten(held, read.invariants, read.notes)
        lines.rewrite_file("".join(line + ending for line in rewritten))
        node = self._graph_node
        for whole in (node, node.practice.reading.in_graph.edge_index.direct_parent(node)):
            whole.place(Location(self.change_file, 1, len(rewritten)))
        return True


class MarkdownUxMap(UxMap):
    """Writes and reads the scope, then the invariants and notes as bullet lists under their own headings.

    A hand-written context file reads too: any other line, or a bullet under any other heading, is a note.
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
        ux_map._read_context(text)
        return ux_map

    def _read_context(self, content: str) -> None:
        """Read the file line by line into this map's scope and context: a bullet goes in the list of the heading it
        is under, and any other line is a note."""
        under: Optional[List[str]] = None
        for line in content.splitlines():
            under = self._read_line(line.strip(), under)

    def _read_line(self, text: str, under: Optional[List[str]]) -> Optional[List[str]]:
        """Read one line into the scope or the context; returns the list a bullet after it goes in, which a heading
        changes."""
        if not text or text == _TITLE:
            return under
        if text.startswith(_SCOPE) and not self.scope:
            self.scope = text[len(_SCOPE):]
        elif text.startswith(_SECTION):
            return self._list_under(text[len(_SECTION):].strip())
        elif text.startswith(_ITEM) and under is not None:
            under.append(text[len(_ITEM):])
        else:
            self.context.notes.append(text)
        return under

    def _list_under(self, heading: str) -> List[str]:
        return self.context.invariants if heading == _INVARIANTS else self.context.notes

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
        """text, the context file's, with invariants as the bullets under its Invariants heading and notes as those under
        its Notes heading, in the place of the bullets the file held there; every other line kept, so a plain line a
        person wrote stays where it is."""
        lines = self._items_replaced(text.splitlines(), _INVARIANTS, invariants)
        return "\n".join(self._items_replaced(lines, _NOTES, notes)) + "\n"

    def context_rewritten(self, lines: List[str], invariants: List[str], notes: List[str]) -> List[str]:
        """lines, those of a context file that is the map's one file, reading as invariants and notes: a plain line is a
        note there as a bullet is, so the line of each item taken out goes, whichever heading it is under."""
        return self._list_rewritten(self._list_rewritten(lines, _INVARIANTS, invariants), _NOTES, notes)

    def _list_rewritten(self, lines: List[str], heading: str, items: List[str]) -> List[str]:
        """lines reading as items in the list of heading: the line of each item kept stays as it is written, and the
        items added after them are bullets after the last of those lines; when that would read otherwise, as for an item
        put between two others, every item is a bullet under heading."""
        read = self._read_at(lines, heading)
        kept = [line for at, line in enumerate(lines) if at not in read or read[at] in items]
        held = self._read_at(kept, heading)
        added = items[len(held):]
        after = max(held, default=-1) + 1
        written = [*kept[:after], *(f"{_ITEM}{item}" for item in added), *kept[after:]] if held else self._with_items(kept, heading, added)
        if list(self._read_at(written, heading).values()) == items:
            return written
        return self._with_items([line for at, line in enumerate(lines) if at not in read], heading, items)

    def _read_at(self, lines: List[str], heading: str) -> dict[int, str]:
        """Each item lines read into the list of heading, by the index of its line."""
        reading, under, found = type(self).create(), None, {}
        items = reading._list_under(heading)
        for at, line in enumerate(lines):
            held = len(items)
            under = reading._read_line(line.strip(), under)
            if len(items) > held:
                found[at] = items[-1]
        return found

    def _items_replaced(self, lines: List[str], heading: str, items: List[str]) -> List[str]:
        """lines with items as the bullets under heading, put where its first bullet was; with no bullet there, after
        what it holds (``_with_items``)."""
        at = next((index for index, line in enumerate(lines) if line.strip() == f"{_SECTION}{heading}"), -1)
        if at < 0:
            return self._with_items(lines, heading, items)
        following = next((index for index in range(at + 1, len(lines)) if lines[index].startswith(_SECTION)), len(lines))
        bullets = [index for index in range(at + 1, following) if lines[index].lstrip().startswith(_ITEM)]
        if not bullets:
            return self._with_items(lines, heading, items)
        kept = [line for index, line in enumerate(lines[:following]) if index not in bullets[1:]]
        first = bullets[0]
        return [*kept[:first], *(f"{_ITEM}{item}" for item in items), *kept[first + 1:], *lines[following:]]

    def _written_onto(self, previous: str, held: UxMap) -> str:
        """previous, the context file's text, with what this map holds and held, the map read from that text, lacks."""
        lines = previous.splitlines()
        if self.scope and self.scope != held.scope:
            lines = self._with_scope(lines)
        gained = [item for item in self.context.invariants if item not in held.context.invariants]
        lines = self._with_items(lines, _INVARIANTS, gained)
        known = [*held.context.notes, *held.context.invariants]
        lines = self._with_items(lines, _NOTES, [item for item in self.context.notes if item not in known])
        return "\n".join(lines) + "\n"

    def _with_scope(self, lines: List[str]) -> List[str]:
        """lines with this map's scope on the scope line; with no such line, on a line of its own under the title; and
        with no scope line for a map that has none."""
        at = next((index for index, line in enumerate(lines) if line.strip().startswith(_SCOPE)), -1)
        if not self.scope:
            return lines if at < 0 else [*lines[:at], *lines[at + 1:]]
        if at >= 0:
            return [*lines[:at], f"{_SCOPE}{self.scope}", *lines[at + 1:]]
        under = next((index + 1 for index, line in enumerate(lines) if line.strip() == _TITLE), 0)
        return [*lines[:under], "", f"{_SCOPE}{self.scope}", *lines[under:]]

    def _with_items(self, lines: List[str], heading: str, items: List[str]) -> List[str]:
        """lines with items as bullets after the last line under heading; with no such heading, under a new one after
        what the file holds."""
        if not items:
            return lines
        bullets = [f"{_ITEM}{item}" for item in items]
        at = next((index for index, line in enumerate(lines) if line.strip() == f"{_SECTION}{heading}"), -1)
        if at < 0:
            while lines and not lines[-1].strip():
                lines = lines[:-1]
            return [*lines, "", f"{_SECTION}{heading}", *bullets]
        following = next((index for index in range(at + 1, len(lines)) if lines[index].startswith(_SECTION)), len(lines))
        last = max(index for index in range(at, following) if lines[index].strip()) + 1
        return [*lines[:last], *bullets, *lines[last:]]

    def save(self) -> str:
        lines = [_TITLE, ""]
        if self.scope:
            lines.extend([f"{_SCOPE}{self.scope}", ""])
        lines.extend(self._section(_INVARIANTS, self.context.invariants))
        lines.extend(self._section(_NOTES, self.context.notes))
        return "\n".join(lines).rstrip() + "\n"

    def _section(self, heading: str, items: List[str]) -> List[str]:
        if not items:
            return []
        return [f"{_SECTION}{heading}", *(f"{_ITEM}{item}" for item in items), ""]
