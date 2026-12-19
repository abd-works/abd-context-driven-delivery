"""OutlineNodeLines. The lines an epic or story of an outline story map is written on: its heading and the description
under it, which an edit rendering the node writes over, and no other line of the file."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from harness.graph.heading_node_lines import MARKED_LEVELS, HeadingNodeLines, without_blank_end

from cdd_guidance.practices.stories.model.estimate_line import estimate_on
from cdd_guidance.practices.stories.model.story_map import Epic, StoryNode
from cdd_guidance.practices.stories.model.markdown.map_reading import _DOCUMENT_SECTION, _OUTLINE_EPIC_PATTERN, _OUTLINE_STORY_PATTERN, estimate_places, heads_outline, opens_section_beside, outline_level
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
    epic's estimate, which a description edit keeps. An estimate written after an epic's last story is the epic's, not the
    story's (``estimate_places``): it stays where the epic's stories end when the story is moved, removed or described, and
    a story put last under the epic goes before it."""

    def heads_next(self, line: str) -> bool:
        return _heads_next(line)

    def level_of(self, line: str) -> int:
        return outline_level(line)

    def ends_outline(self, line: str) -> bool:
        return bool(_DOCUMENT_SECTION.match(line))

    @property
    def _span(self) -> tuple[int, int]:
        return self._up_to_estimate(*self._up_to_section_beside(*super()._span))

    @property
    def _span_with_under(self) -> tuple[int, int]:
        return self._up_to_estimate(*self._up_to_section_beside(*super()._span_with_under))

    @property
    def _is_story(self) -> bool:
        return _OUTLINE_STORY_PATTERN.match(self._stripped[self._start - 1]) is not None

    def _last_line_under(self, parent: Node) -> int:
        """The line the last node under parent ends on, which this one goes after: a story before parent's estimate, when
        that is written after its stories."""
        end = super()._last_line_under(parent)
        at = self.of(parent)._estimate_after_stories(self.start_of(parent), end) if self._is_story else 0
        return at - 1 if at else end

    def _up_to_estimate(self, start: int, end: int) -> tuple[int, int]:
        """The lines from start to end, a story's, up to the estimate of its epic, with the blank lines above that, when
        nothing is written after it."""
        at = self._estimate_after(start, end)
        return (start, at - 1) if at and not any(line.strip() for line in self._stripped[at:end]) else (start, end)

    def _estimate_after(self, start: int, end: int) -> int:
        """The line among start to end, a story's, that its epic's estimate is written on; 0 when none is, or when they
        are an epic's."""
        lines = self._stripped
        if not self._is_story or not any(map(estimate_on, lines[start:end])):
            return 0
        return next((at + 1 for at in estimate_places(lines).values() if start <= at < end), 0)

    def _estimate_after_stories(self, start: int, end: int) -> int:
        """The line of the estimate of this epic, written on lines start to end, when it is written after its last story
        and no epic is under it; 0 otherwise."""
        lines = self._stripped
        headed = [at for at in range(start, end) if heads_outline(lines[at])]
        at = estimate_places(lines).get(start - 1, 0)
        return at + 1 if headed and headed[-1] < at and _OUTLINE_STORY_PATTERN.match(lines[headed[-1]]) is not None else 0

    def _estimate_set_apart(self) -> None:
        """Have the estimate written among the lines of this story, or after the stories of this epic, stand after them
        all, between blank lines, so they are one run of lines an edit takes and puts beside it."""
        lines = self._stripped
        start, end = self._up_to_section_beside(*super()._span_with_under)
        at = self._estimate_after(start, end) or self._estimate_after_stories(start, end)
        if not at:
            return
        above, below = without_blank_end(lines[start:at - 1]), without_blank_end(lines[at:end])
        if lines[at - 2].strip() or below:
            ending = [""] if end < len(lines) else [""] * (end - at - len(below))
            self._replace(start + len(above) + 1, end, [*below, "", lines[at - 1], *ending])

    @property
    def text(self) -> list[str]:
        """Its lines, the estimate of its epic left out when text of its own is written after that."""
        start, end = self._span
        at = self._estimate_after(start, end)
        return super().text if not at else [line for number, line in enumerate(super().text, start) if number != at]

    def write_over(self, lines: list[str]) -> None:
        self._estimate_set_apart()
        super().write_over(lines)

    def described(self, description: str) -> None:
        self._estimate_set_apart()
        super().described(description)

    def taken_out_with_under(self) -> None:
        self._estimate_set_apart()
        lines, (start, end) = self._stripped, self._span_with_under
        if self._is_story and end < len(lines) and estimate_on(lines[end]) and self._listed_above(lines, start):
            # The last of a list of stories: the blank line after it goes on parting the list from the estimate.
            self._replace(start, start + len(without_blank_end(lines[start:end])), [])
            return
        super().taken_out_with_under()

    def moved_before(self, other: Node) -> bool:
        self._estimate_set_apart()
        return super().moved_before(other)

    def moved_under(self, parent: Node, before: Node | None = None) -> bool:
        self._estimate_set_apart()
        if self._is_story:
            self.of(parent)._estimate_set_apart()
        return super().moved_under(parent, before)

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
        if self._is_story:
            self._estimate_set_apart()
        lines = self._stripped
        end = self._span_with_under[1] if under else self._span[1]
        heading = outline_heading(part, level)
        start = self._node.source.start_line
        if under and start > 1 and lines[start - 2].strip() and not without_blank_end(lines[start:end]):
            # Its heading alone, listed on the line after the node above it: the new heading joins that list.
            self._replace(start + 1, start, [heading])
            return start + 1
        put = [heading, ""] if end and not lines[end - 1].strip() else ["", heading]
        self._replace(end + 1, end, put)
        return end + 1 + put.index(heading)

    def heading_put_before(self, part: StoryNode) -> int:
        """Put in the heading of part, an epic or story just added before this one, at this one's level, just before
        this one's heading, parted from it by a blank line (``put_before``); every line below it moves down. Answer the
        line the heading is put on."""
        if self._is_story:
            self._estimate_set_apart()
        return self.put_before([outline_heading(part, self.level_of(self.text[0]))])


def outline_heading(part: StoryNode, level: int) -> str:
    """The heading an outline story map writes part, an epic or story, at level with: a story's points from its actor,
    or from no one when it names none (``--> name``)."""
    mark = "(E)" if isinstance(part, Epic) else " ".join([part.story_type.outline_mark, *([part.actor] if part.actors else []), "-->"])
    return f"{'#' * min(level, MARKED_LEVELS)} {mark} {part.name}"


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


def _heads_next(line: str) -> bool:
    """Whether line opens the next epic or story, or one of the document's own sections, which end a node's lines."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line) or _DOCUMENT_SECTION.match(line))
