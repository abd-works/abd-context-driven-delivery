"""OutlineNodeLines. The lines an epic or story of an outline story map is written on: its heading and the description
under it, which a rename or a description edit writes, and no other line of the file."""

from __future__ import annotations

from harness.graph.node_lines import NodeLines
from harness.markdown.identity_mark import IdentityMark

from cdd_guidance.practices.stories.model.markdown.map_reading import _DOCUMENT_SECTION, _OUTLINE_EPIC_PATTERN, _OUTLINE_ESTIMATE_PATTERN, _OUTLINE_STORY_PATTERN


class OutlineNodeLines(NodeLines):
    """*OutlineNodeLines* are the lines an outline story map writes one epic or story on: its heading, and the lines
    under it up to the next epic or story heading, or to the first of the document's own sections after the map, as
    the outline's read takes them (*OutlineMapReading*). The lines under the heading hold its description, and an
    epic's estimate, which a description edit keeps."""

    @property
    def _span(self) -> tuple[int, int]:
        lines = [line.rstrip("\r\n") for line in self._file_lines]
        start = self._node.source.start_line
        end = start
        while end < len(lines) and not _heads_next(lines[end]):
            end += 1
        return start, end

    def renamed(self, old: str, new: str) -> bool:
        """Write new in place of old in its heading, the last place the heading writes it before its identity mark,
        every link and mark around it kept; whether the heading wrote old, and so was written."""
        start, _ = self._span
        heading = self.text[0]
        at = IdentityMark(heading).words.rfind(old)
        if at < 0:
            return False
        self._replace(start, start, [heading[:at] + new + heading[at + len(old):]])
        return True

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
        """Take out its heading, the lines under it and every epic or story under it, up to the next heading as high
        as its own or the first of the document's own sections; the last node of the file takes the blank lines above
        it with it, so the file ends as it did."""
        lines = [line.rstrip("\r\n") for line in self._file_lines]
        start = self._node.source.start_line
        level = _level(lines[start - 1])
        end = start
        while end < len(lines) and not _DOCUMENT_SECTION.match(lines[end]) and not (_heads_next(lines[end]) and _level(lines[end]) <= level):
            end += 1
        while end == len(lines) and start > 1 and not lines[start - 2].strip():
            start -= 1
        self._replace(start, end, [])


def _without_blank_end(lines: list[str]) -> list[str]:
    """lines without the blank lines they end with."""
    end = len(lines)
    while end and not lines[end - 1].strip():
        end -= 1
    return lines[:end]


def _level(line: str) -> int:
    """How high the epic or story heading line stands: its count of heading marks, or, for an outline written as
    indented lines, below every marked heading by its indent."""
    found = _OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line)
    return len(found.group("marks")) if found.group("marks") else 7 + len(found.group("indent"))


def _heads_next(line: str) -> bool:
    """Whether line opens the next epic or story, or one of the document's own sections, which end a node's lines."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line) or _DOCUMENT_SECTION.match(line))
