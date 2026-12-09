"""OutlineNodeLines. The lines an epic or story of an outline story map is written on: its heading and the description
under it, which a rename or a description edit writes, and no other line of the file."""

from __future__ import annotations

import re

from harness.graph.heading_node_lines import MARKED_LEVELS, HeadingNodeLines, without_blank_end

from cdd_guidance.practices.stories.model.story_map import Epic, StoryNode
from cdd_guidance.practices.stories.model.markdown.map_reading import _DOCUMENT_SECTION, _OUTLINE_EPIC_PATTERN, _OUTLINE_ESTIMATE_PATTERN, _OUTLINE_STORY_PATTERN


# A story heading's marks and kind, the actor it points from when it names one, and its name.
_STORY_HEADING_PARTS = re.compile(r"^(?P<mark>\s*(?:#{1,6}\s+)?\(S(?::\w+)?\)\s+)(?:(?:.*?)\s*-->\s*)?(?P<name>.+)$")


class OutlineNodeLines(HeadingNodeLines):
    """*OutlineNodeLines* are the lines an outline story map writes one epic or story on: its heading, and the lines
    under it up to the next epic or story heading, or to the first of the document's own sections after the map, as
    the outline's read takes them (*OutlineMapReading*). The lines under the heading hold its description, and an
    epic's estimate, which a description edit keeps."""

    def heads_next(self, line: str) -> bool:
        return _heads_next(line)

    def level_of(self, line: str) -> int:
        return _level(line)

    def ends_outline(self, line: str) -> bool:
        return bool(_DOCUMENT_SECTION.match(line))

    def described(self, description: str) -> None:
        """Write description as the paragraph under its heading, after any estimate line, keeping the blank lines it
        ended with before the next heading; no paragraph for an empty description."""
        held = self.text
        heading, under = held[0], held[1:]
        estimates = [at for at, line in enumerate(under) if _OUTLINE_ESTIMATE_PATTERN.match(line)]
        kept = [line for line in under[: estimates[-1] + 1] if not line.strip() or _OUTLINE_ESTIMATE_PATTERN.match(line)] if estimates else []
        paragraph = ["", *description.strip().splitlines()] if description.strip() else []
        ending = [""] * (len(under) - len(without_blank_end(under)))
        self.write_over([heading, *kept, *paragraph, *ending])

    def heading_put_after(self, part: StoryNode, level: int, under: bool) -> None:
        """Put in the heading of part, an epic or story just added, at level, carrying part's identity, just after its
        own heading and the lines under it, or after every epic or story under it too when under; every line below it
        moves down. A story's heading points from its actor, or from no one when it names none (``--> name``)."""
        lines = self._stripped
        end = self._span_with_under[1] if under else self._span[1]
        mark = "(E)" if isinstance(part, Epic) else " ".join([part.story_type.outline_mark, *part.actors[:1], "-->"])
        heading = f"{'#' * min(level, MARKED_LEVELS)} {mark} {part.name}"
        start = self._node.source.start_line
        if under and start > 1 and lines[start - 2].strip() and not without_blank_end(lines[start:end]):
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


def _level(line: str) -> int:
    """How high the epic or story heading line stands: its count of heading marks, or, for an outline written as
    indented lines, below every marked heading by its indent."""
    found = _OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line)
    return len(found.group("marks")) if found.group("marks") else MARKED_LEVELS + 1 + len(found.group("indent"))


def _heads_next(line: str) -> bool:
    """Whether line opens the next epic or story, or one of the document's own sections, which end a node's lines."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line) or _DOCUMENT_SECTION.match(line))
