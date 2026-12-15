"""OutlineNodeLines. The lines an epic or story of an outline story map is written on: its heading and the description
under it, which an edit rendering the node writes over, and no other line of the file."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from harness.graph.heading_node_lines import MARKED_LEVELS, HeadingNodeLines, without_blank_end

from cdd_guidance.practices.stories.model.story_map import Epic, StoryNode
from cdd_guidance.practices.stories.model.markdown.map_reading import _DOCUMENT_SECTION, _OUTLINE_EPIC_PATTERN, _OUTLINE_STORY_PATTERN, opens_section_beside
from cdd_guidance.practices.stories.model.story_map_files import is_story_map_file

from cdd_guidance.practices.stories.model.markdown.scenario_file import ends_story_notes

# A markdown heading, of one to six marks.
_MARKED_HEADING = re.compile(r"^#{1,6}\s+\S")

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node
    from harness.graph.location import Location


class OutlineNodeLines(HeadingNodeLines):
    """*OutlineNodeLines* are the lines an outline story map writes one epic or story on: its heading, and the lines
    under it up to the next epic or story heading, to the first of the document's own sections after the map, or to a
    section a person wrote beside it (``opens_section_beside``), as the outline's read takes them (*OutlineMapReading*). The lines under the heading hold its description, and an
    epic's estimate, which a description edit keeps."""

    def heads_next(self, line: str) -> bool:
        return _heads_next(line)

    def level_of(self, line: str) -> int:
        return outline_level(line)

    def ends_outline(self, line: str) -> bool:
        return bool(_DOCUMENT_SECTION.match(line))

    @property
    def _span(self) -> tuple[int, int]:
        return self._up_to_section_beside(*super()._span)

    @property
    def _span_with_under(self) -> tuple[int, int]:
        return self._up_to_section_beside(*super()._span_with_under)

    def _up_to_section_beside(self, start: int, end: int) -> tuple[int, int]:
        """The lines from start to end, up to a section a person wrote beside the epic or story."""
        lines = self._stripped
        return start, next((at for at in range(start, end) if opens_section_beside(lines[at], lines[start - 1])), end)

    def heading_held_in(self, description: str) -> Optional[str]:
        """The first line of description an outline story map would read as more than a description: a heading of any
        level, which the outline's reading takes as an epic, a story or a section of its own; none when it holds
        none."""
        return next((line for line in description.splitlines() if _MARKED_HEADING.match(line) or self.heads_next(line)), None)

    def heading_put_after(self, part: StoryNode, level: int, under: bool) -> int:
        """Put in the heading of part, an epic or story just added, at level, carrying part's identity, just after its
        own heading and the lines under it, or after every epic or story under it too when under; every line below it
        moves down. A story's heading points from its actor, or from no one when it names none (``--> name``). Answer
        the line the heading is put on."""
        lines = self._stripped
        end = self._span_with_under[1] if under else self._span[1]
        mark = "(E)" if isinstance(part, Epic) else " ".join([part.story_type.outline_mark, *([part.actor] if part.actors else []), "-->"])
        heading = f"{'#' * min(level, MARKED_LEVELS)} {mark} {part.name}"
        start = self._node.source.start_line
        if under and start > 1 and lines[start - 2].strip() and not without_blank_end(lines[start:end]):
            # Its heading alone, listed on the line after the node above it: the new heading joins that list.
            self._replace(start + 1, start, [heading])
            return start + 1
        put = [heading, ""] if end and not lines[end - 1].strip() else ["", heading]
        self._replace(end + 1, end, put)
        return end + 1 + put.index(heading)


def heading_lines(node: Node, texts: FileTexts, place: Optional[Location]) -> HeadingNodeLines:
    """The lines node, an epic or story, is headed on at place, else where it is read from: on a story map as the
    outline heads it (*OutlineNodeLines*), in a scenarios file as a markdown heading heads it, up to the next heading
    (*HeadingNodeLines*)."""
    file = (place or node.source).file
    headed = OutlineNodeLines if is_story_map_file(Path(node.practice.reading.in_graph.source_root) / file) else NotesNodeLines
    return headed(node, texts, place)


class NotesNodeLines(HeadingNodeLines):
    """*NotesNodeLines* are the lines a scenarios file writes a story or sub-epic on: its heading, and the notes under
    it, as the file's reading takes them (``ends_story_notes``): every line up to its scenarios, backgrounds, examples or
    Behaviors heading, the next story or sub-epic, or a step, so a heading of other words, such as Domain terms or
    Evidence, stays in its notes."""

    def heads_next(self, line: str) -> bool:
        return ends_story_notes(line)

    def heading_held_in(self, description: str) -> Optional[str]:
        """The first line of description that would not be read back as part of it: one that ends the notes, or a
        heading as high as the node's own, which would head a part of the file's outline; none when every line is
        read back."""
        own = self.level_of(self.text[0])
        return next((line for line in description.splitlines() if self.heads_next(line) or self.level_of(line) <= own), None)


def outline_level(line: str) -> int:
    """How high the epic or story heading line stands: its count of heading marks, or, for an outline written as
    indented lines, below every marked heading by its indent."""
    found = _OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line)
    return len(found.group("marks")) if found.group("marks") else MARKED_LEVELS + 1 + len(found.group("indent"))


def _heads_next(line: str) -> bool:
    """Whether line opens the next epic or story, or one of the document's own sections, which end a node's lines."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line) or _DOCUMENT_SECTION.match(line))
