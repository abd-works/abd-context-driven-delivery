"""OutlineNodeLines. The lines an epic or story of an outline story map is written on: its heading and the description
under it, which a rename or a description edit writes, and no other line of the file."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.node_lines import NodeLines

if TYPE_CHECKING:
    from harness.graph.graph import Node

from cdd_guidance.practices.stories.model.story_map import Epic, StoryNode
from cdd_guidance.practices.stories.model.markdown.map_reading import _DOCUMENT_SECTION, _OUTLINE_EPIC_PATTERN, _OUTLINE_ESTIMATE_PATTERN, _OUTLINE_STORY_PATTERN, start_taken_out


# A story heading's marks and kind, the actor it points from when it names one, and its name.
_STORY_HEADING_PARTS = re.compile(r"^(?P<mark>\s*(?:#{1,6}\s+)?\(S(?::\w+)?\)\s+)(?:(?:.*?)\s*-->\s*)?(?P<name>.+)$")
# The levels a heading of marks stands at; an outline written as indented lines stands below them all.
_MARKED_LEVELS = 6


class OutlineNodeLines(NodeLines):
    """*OutlineNodeLines* are the lines an outline story map writes one epic or story on: its heading, and the lines
    under it up to the next epic or story heading, or to the first of the document's own sections after the map, as
    the outline's read takes them (*OutlineMapReading*). The lines under the heading hold its description, and an
    epic's estimate, which a description edit keeps."""

    @property
    def _span(self) -> tuple[int, int]:
        if self._place is not None:
            return super()._span
        lines = self._stripped
        start = self._node.source.start_line
        end = start
        while end < len(lines) and not _heads_next(lines[end]):
            end += 1
        return start, end

    def described(self, description: str) -> None:
        """Write description as the paragraph under its heading, after any estimate line, keeping the blank lines it
        ended with before the next heading; no paragraph for an empty description."""
        held = self.text
        heading, under = held[0], held[1:]
        estimates = [at for at, line in enumerate(under) if _OUTLINE_ESTIMATE_PATTERN.match(line)]
        kept = [line for line in under[: estimates[-1] + 1] if not line.strip() or _OUTLINE_ESTIMATE_PATTERN.match(line)] if estimates else []
        paragraph = ["", *description.strip().splitlines()] if description.strip() else []
        ending = [""] * (len(under) - len(_without_blank_end(under)))
        self.write_over([heading, *kept, *paragraph, *ending])

    def taken_out_with_under(self) -> None:
        """Take out its heading, the lines under it and every epic or story under it (``_span_with_under``); the last
        node of the file takes the blank lines above it with it, so the file ends as it did."""
        start, end = self._span_with_under
        self._replace(start_taken_out(self._stripped, start, end), end, [])

    def moved_before(self, other: Node) -> bool:
        """Move its heading, the lines under it and every epic or story under it to just before other's heading, each
        heading among them raised or lowered by as many levels as other's heading stands above or below its own; whether
        it moved, which it does not when other is under it, when either is written as indented lines with no heading
        marks, or when its heading and description end the file or meet the next heading without a blank line, which a
        move puts before another node."""
        lines = self._stripped
        start, end = self._span_with_under
        target = other.source.start_line
        heads = [_level(lines[start - 1]), _level(lines[target - 1])]
        if start <= target <= end or max(heads) > _MARKED_LEVELS:
            return False
        own = start + len(_without_blank_end(lines[start:end]))
        if own == start < end and (start == 1 or not lines[start - 2].strip()) and lines[target - 2].strip():
            # Its heading alone between blank lines, moved into a list of headings on the lines after each other: the
            # blank lines below it are taken out first, the one above it left to part what stood around it.
            self._replace(start + 1, end, [])
            lines, end, target = self._stripped, start, other.source.start_line
        if (start > 1 and lines[start - 2].strip()) or (lines[end - 1].strip() and own == start):
            # Listed on the line after the node above it, or a heading alone on the line before the next: the blank
            # lines around it part a list from the nodes beside it, so they stay where they are and only its own lines
            # move.
            end = own
        elif lines[end - 1].strip():
            return False
        ending = self._texts.new_line(self._path)
        block = [f"{_shifted(line, heads[1] - heads[0])}{ending}" for line in lines[start - 1:end]]
        self._move_block(start, end, target, block)
        return True

    def heading_put_after(self, part: StoryNode, level: int, under: bool) -> None:
        """Put in the heading of part, an epic or story just added, at level, carrying part's identity, just after its
        own heading and the lines under it, or after every epic or story under it too when under; every line below it
        moves down. A story's heading points from its actor, or from no one when it names none (``--> name``)."""
        lines = self._stripped
        end = self._span_with_under[1] if under else self._span[1]
        mark = "(E)" if isinstance(part, Epic) else " ".join([part.story_type.outline_mark, *part.actors[:1], "-->"])
        heading = f"{'#' * min(level, _MARKED_LEVELS)} {mark} {part.name}"
        start = self._node.source.start_line
        if under and start > 1 and lines[start - 2].strip() and not _without_blank_end(lines[start:end]):
            # Its heading alone, listed on the line after the node above it: the new heading joins that list.
            self._replace(start + 1, start, [heading])
            return
        put = [heading, ""] if end and not lines[end - 1].strip() else ["", heading]
        self._replace(end + 1, end, put)

    def actor_changed(self, actor: str) -> bool:
        """Write actor as the one its story heading points from (``(S) actor --> name``), or no one when actor is empty
        (``(S) --> name``), the heading's marks, kind, name and identity kept; whether the line is a story heading, and
        so was written."""
        start = self._node.source.start_line
        heading = self._stripped[start - 1]
        found = _STORY_HEADING_PARTS.match(heading)
        if found is None:
            return False
        self._replace(start, start, [f"{found.group('mark')}{' '.join([*([actor] if actor else []), '-->'])} {found.group('name')}"])
        return True

    def moved_under(self, parent: Node) -> bool:
        """Move its heading, the lines under it and every epic or story under it to be the last lines of parent and the
        nodes under parent, each heading one level below parent's; whether it moved, which it does not under a node of
        its own, when either is written as indented lines with no heading marks, or when its lines or parent's end the
        file without a blank line."""
        lines = self._stripped
        start, end = self._span_with_under
        holder = OutlineNodeLines(parent, self._texts)
        held_start, held_end = holder._span_with_under
        heads = [_level(lines[start - 1]), _level(lines[held_start - 1])]
        ends_file = end == len(lines) and start > 1 and not lines[start - 2].strip()
        if start <= held_start <= end or max(heads) > _MARKED_LEVELS or (lines[end - 1].strip() and not ends_file) or lines[held_end - 1].strip():
            return False
        ending = self._texts.new_line(self._path)
        block = [f"{_shifted(line, heads[1] + 1 - heads[0])}{ending}" for line in lines[start - 1:end]]
        if lines[end - 1].strip():
            # Its lines end the file with no blank line after them: they move with the blank line above them, put in
            # before the blank line that ends parent's lines, so the file ends as it did, on the lines above them.
            self._move_block(start - 1, end, held_end, [ending, *block])
            return True
        self._move_block(start, end, held_end + 1, block)
        return True

    @property
    def level(self) -> int:
        """How high its heading stands."""
        return _level(self._stripped[self._node.source.start_line - 1])


    @property
    def _span_with_under(self) -> tuple[int, int]:
        """Its first and last lines with every epic or story under it: up to the next heading as high as its own, or
        the first of the document's own sections."""
        lines = self._stripped
        start = self._node.source.start_line
        level = _level(lines[start - 1])
        end = start
        while end < len(lines) and not _DOCUMENT_SECTION.match(lines[end]) and not (_heads_next(lines[end]) and _level(lines[end]) <= level):
            end += 1
        return start, end

def _without_blank_end(lines: list[str]) -> list[str]:
    """lines without the blank lines they end with."""
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    return lines[:end]


def _shifted(line: str, levels: int) -> str:
    """line with its epic or story heading marks raised or lowered by levels; any other line as it is."""
    marks = re.match(r"^#{1,6}(?= )", line)
    if marks is None or not levels or not _heads_next(line):
        return line
    return "#" * max(1, len(marks.group(0)) + levels) + line[len(marks.group(0)):]


def _level(line: str) -> int:
    """How high the epic or story heading line stands: its count of heading marks, or, for an outline written as
    indented lines, below every marked heading by its indent."""
    found = _OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line)
    return len(found.group("marks")) if found.group("marks") else _MARKED_LEVELS + 1 + len(found.group("indent"))


def _heads_next(line: str) -> bool:
    """Whether line opens the next epic or story, or one of the document's own sections, which end a node's lines."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line) or _DOCUMENT_SECTION.match(line))
