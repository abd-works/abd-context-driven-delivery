"""A markdown story map as it is read, in either of its notations: headings and bullets (`# Epic`, `## Sub-epic`,
`- Story`), or the outline (`# (E) Epic`, `## (S) actor --> Story`).

Each read is a reading made for it, which keeps where the read is (the line, the epic and sub-epics it is under, the
story it is in) and names on each node the line of the file it was read on, so the map's nodes hold none of it.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Set, Tuple

from harness.graph.heading_node_lines import MARKED_LEVELS, without_blank_end
from harness.graph.same_places import SamePlaces, tree_places
from harness.guidance.rewritten_lines import RewrittenLines
from harness.markdown.markdown import heading_anchor


from cdd_guidance.practices.stories.model.estimate_line import counts_stories, estimate_line, estimate_on
from cdd_guidance.practices.stories.model.markdown.links import LINK, unlink
from cdd_guidance.practices.stories.model.markdown.markup import strip_backticks
from cdd_guidance.practices.stories.model.markdown.scenario_file import HEADING_PATTERN
from cdd_guidance.practices.stories.model.story_map_files import source_at
from cdd_guidance.practices.stories.model.story_map import Story, StoryType, actors_in

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
    from cdd_guidance.practices.stories.model.story_map import Epic, StoryNode

_BULLET_PATTERN = re.compile(r"^(\s*)-\s+(.+)$")
_NUMBERED_PATTERN = re.compile(r"^(\s*)\d+\.\s+(.+)$")
_OUTLINE_EPIC_PATTERN = re.compile(r"^(?P<indent>\s*)(?:(?P<marks>#{1,6})\s+)?\(E\)\s+(?P<name>.+)$")
_OUTLINE_STORY_PATTERN = re.compile(r"^(?P<indent>\s*)(?:(?P<marks>#{1,6})\s+)?\(S(?::(?P<kind>\w+))?\)\s+(?P<name>.+)$")
# A label is followed by its evidence after a colon, or opens a line and ends its own sentence.
_EVIDENCE_LABEL = re.compile(r"\b(Observed|Inferred|Intended):|^\s*(Observed|Inferred|Intended)\.", re.IGNORECASE)
_DOC_TITLE_PREFIXES = ("story map", "thin slic", "acceptance criteria", "specification by example")
_NON_STORY_SECTIONS = {"context gaps", "validation results"}
# The spaces an outline line written before `#` marks were used is indented by for each level.
_OUTLINE_INDENT = 4
# A line that closes the outline and opens the document's own sections after it: a rule, or a heading of the first two
# levels that heads no epic or story, such as a discovery document's `## Scope boundary`.
_DOCUMENT_SECTION = re.compile(r"^(?:-{3,}|#{1,2}\s+(?!\(E\)|\(S[:)]).+)\s*$")

_HEADING = re.compile(r"^(?P<marks>#{1,6})\s+\S")
# The level of an epic or story written as an indented line, below every marked heading.
_BELOW_MARKS = 7


def opens_section_beside(line: str, heading: str) -> bool:
    """Whether line heads a section a person wrote beside the epic or story heading heads, not under it: a heading of no
    epic or story, as high as that one or higher, which ends its lines."""
    found = _HEADING.match(line)
    if found is None or heads_outline(line):
        return False
    own = _HEADING.match(heading)
    return len(found.group("marks")) <= (len(own.group("marks")) if own else _BELOW_MARKS)


def heads_outline(line: str) -> bool:
    """Whether line heads an epic or a story of a story map in the outline notation."""
    return bool(_OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line))


def heads_epic(line: str) -> bool:
    """Whether line heads an epic or a sub-epic of a story map in the outline notation."""
    return _OUTLINE_EPIC_PATTERN.match(line) is not None


def closes_estimates(line: str) -> bool:
    """Whether line ends the lines an epic's estimate may be written on: a section of the person's own, at any level, or
    a rule. What is under it is no part of the epic or story above."""
    return not heads_outline(line) and bool(_HEADING.match(line) or _DOCUMENT_SECTION.match(line))


def outline_level(line: str) -> int:
    """How high the epic or story heading line stands: its count of heading marks, or, for an outline written as
    indented lines, below every marked heading by its indent."""
    found = _OUTLINE_EPIC_PATTERN.match(line) or _OUTLINE_STORY_PATTERN.match(line)
    return len(found.group("marks")) if found.group("marks") else MARKED_LEVELS + 1 + len(found.group("indent"))


def estimate_places(lines: Sequence[str]) -> Dict[int, int]:
    """The line each epic's estimate is written on among lines, a story map's, by the line that heads the epic, both
    counted from 0, for a read and an edit alike: an ``* approx`` line under the epic's own heading, or the last one after
    its last story, the one that counts stories (``counts_stories``) before one that does not; none in a section of the
    person's own. Such a line under an earlier story, or one of two under the last, is the person's own bullet."""
    under: Dict[int, List[int]] = {}
    holders: List[Tuple[int, int]] = []
    is_under_story, is_own_section = False, False
    last: Dict[int, List[int]] = {}
    for at, line in enumerate(lines):
        if heads_outline(line):
            level, is_own_section, is_under_story = outline_level(line), False, not heads_epic(line)
            while holders and holders[-1][0] >= level:
                holders.pop()
            if is_under_story and holders:
                last[holders[-1][1]] = []
            elif not is_under_story:
                holders.append((level, at))
                under[at], last[at] = [], []
            continue
        is_own_section = is_own_section or closes_estimates(line)
        if holders and not is_own_section and estimate_on(line):
            (last if is_under_story else under)[holders[-1][1]].append(at)
    found: Dict[int, int] = {}
    for heading, held in under.items():
        written = [*held, *last[heading][-1:]]
        if written:
            found[heading] = next((at for at in written if counts_stories(estimate_on(lines[at]))), written[0])
    return found


def is_outline(lines: List[str]) -> bool:
    """Whether the lines are a story map in the outline notation."""
    return any(heads_outline(line) for line in lines)


def has_map_structure(lines: List[str]) -> bool:
    """Whether any line is a heading, bullet, or outline line a story map is made of."""
    patterns = (HEADING_PATTERN, _BULLET_PATTERN, _OUTLINE_EPIC_PATTERN, _OUTLINE_STORY_PATTERN)
    return any(pattern.match(line) for line in lines for pattern in patterns) or any(map(estimate_on, lines))


def read_map(adapter: "MarkdownStoryMap", lines: List[str], file: str) -> "MarkdownStoryMap":
    """The story map lines write, read by the reading made for their notation, each node naming its line of file."""
    reading = OutlineMapReading if is_outline(lines) else HeadingMapReading
    return reading(adapter, file).read(lines)


def read_node(adapter: "MarkdownStoryMap", lines: List[str]) -> Optional["StoryNode"]:
    """The one epic or story lines of an outline story map write, read by a reading made for it alone, so no reading is
    left holding the epic no line writes (*OutlineMapReading* ``read_one``)."""
    return OutlineMapReading(adapter, "").read_one(lines)


def read_at(node: "StoryNode", file: str, line: int) -> None:
    """node was read on line of file, which it names as its source, a map read from text alone naming no file."""
    if file and line:
        node.source = source_at(file, line)


class MapReading:
    """One read of a story map's text: the format adapter whose epics and stories it makes (adapter), the map it fills, the
    file it names on each node, the line being read, and the epic and the sub-epics it is under."""

    def __init__(self, adapter: "MarkdownStoryMap", file: str) -> None:
        self.adapter = adapter
        self.file = file
        self.story_map = type(adapter)()
        self.epic = None
        self.sub_epics: List = []
        self.number, self.line, self.raw = 0, "", ""

    def read(self, lines: List[str]):
        """The story map the lines write, in the notation this reading reads."""
        for number, line in enumerate(lines, start=1):
            self._take(number, line)
            if self.raw.strip():
                self._read_line()
        return self.story_map

    def _take(self, number: int, line: str) -> None:
        """Read line, the line at number, as written (line) and without its line ending (raw)."""
        self.number, self.line, self.raw = number, line, line.removesuffix("\n")
        return self.story_map

    def _read_line(self) -> None:
        raise NotImplementedError(f"{type(self).__name__} must read a line")

    def _open_epic(self, name: str) -> None:
        """A top-level epic, read on this line."""
        self.epic = self.adapter.epic_class(name, len(self.story_map.epics) + 1)
        read_at(self.epic, self.file, self.number)
        self.story_map.epics.append(self.epic)
        self.sub_epics = []

    def _open_sub_epic(self, name: str, depth: int) -> None:
        """A sub-epic at depth below the epic, read on this line, under the sub-epic one level above it."""
        while len(self.sub_epics) >= depth:
            self.sub_epics.pop()
        siblings = self.sub_epics[-1].epics if self.sub_epics else self.epic.epics
        sub = self.adapter.epic_class(name, len(siblings) + 1)
        read_at(sub, self.file, self.number)
        siblings.append(sub)
        self.sub_epics.append(sub)

    def _story(self, name: str, parent: "Epic", story_type: StoryType = StoryType.USER) -> "Story":
        """A story under parent, read on this line."""
        story = self.adapter.story_class(name, len(parent.stories) + 1, story_type)
        read_at(story, self.file, self.number)
        parent.stories.append(story)
        return story


class HeadingMapReading(MapReading):
    """A story map written as headings and bullets: `#` epics, deeper headings sub-epics, `-` stories, and their
    scenarios as indented or numbered lines below them."""

    def __init__(self, adapter: "MarkdownStoryMap", file: str) -> None:
        super().__init__(adapter, file)
        self.story = None
        self.epic_heading_depth: Optional[int] = None
        self.ignored_heading_depth: Optional[int] = None

    def _read_line(self) -> None:
        if not self._skips_ignored_section():
            self._accept_heading() or self._accept_bullet() or self._accept_numbered()

    def _skips_ignored_section(self) -> bool:
        """Whether this line sits in a section that holds no stories, such as the context gaps."""
        if self.ignored_heading_depth is None:
            return False
        heading = HEADING_PATTERN.match(self.raw)
        if heading is None or len(heading.group(1)) > self.ignored_heading_depth:
            return True
        self.ignored_heading_depth = None
        return False

    def _accept_heading(self) -> bool:
        heading = HEADING_PATTERN.match(self.raw)
        if heading is None:
            return False
        depth, name = len(heading.group(1)), heading.group(2).strip()
        lowered = name.lower()
        if any(lowered.startswith(prefix) for prefix in _DOC_TITLE_PREFIXES):
            return True
        if lowered in _NON_STORY_SECTIONS:
            self.ignored_heading_depth = depth
            return True
        if lowered.startswith("story:"):
            self._named_story(name.split(":", 1)[1].strip() or name)
            return True
        if self._is_epic_heading(depth):
            self._open_heading_epic(name, depth)
            return True
        if self.epic is not None:
            self._accept_nested_heading(name, depth)
        return True

    def _open_heading_epic(self, name: str, depth: int) -> None:
        """An epic heading: the first one sets the depth every later epic heading is written at."""
        if self.epic_heading_depth is None:
            self.epic_heading_depth = depth
        self._open_epic(name)
        self.story = None

    def _is_epic_heading(self, depth: int) -> bool:
        return self.epic is None or depth == 1 or (self.epic_heading_depth is not None and depth <= self.epic_heading_depth)

    def _accept_nested_heading(self, name: str, depth: int) -> None:
        if self.epic_heading_depth is None:
            self.epic_heading_depth = 1
        relative_depth = max(depth - self.epic_heading_depth, 1)
        if relative_depth >= 2:
            self._named_story(name)
            return
        self._open_sub_epic(name, relative_depth)
        self.story = None

    def _named_story(self, name: str) -> None:
        self.story = self._story(name, self._holding_sub_epic())

    def _listed_scenario(self, text: str) -> None:
        """A scenario listed under the story being read."""
        scenario = self.adapter.story_class.scenario_class(text, len(self.story.scenarios) + 1)
        read_at(scenario, self.file, self.number)
        self.story.scenarios.append(scenario)

    def _accept_bullet(self) -> bool:
        bullet = _BULLET_PATTERN.match(self.raw)
        if bullet is None:
            return False
        indent, text = len(bullet.group(1)) // 2, bullet.group(2).strip()
        if indent == 0 and self.epic is not None:
            self._named_story(text)
        elif indent >= 1 and self.story is not None:
            self._listed_scenario(text)
        return True

    def _accept_numbered(self) -> bool:
        numbered = _NUMBERED_PATTERN.match(self.raw)
        if numbered is None or self.story is None:
            return False
        self._listed_scenario(re.sub(r"^\*\*(WHEN|THEN|AND|BUT)\*\*\s*", "", numbered.group(2).strip(), flags=re.IGNORECASE))
        return True

    def _holding_sub_epic(self):
        """The sub-epic a story read now sits under: the innermost one open, else one named for the epic, made the
        first time a story needs it; an epic called Imported holds stories read before any epic."""
        if self.sub_epics:
            return self.sub_epics[-1]
        if self.epic is None:
            self.epic = self.adapter.epic_class("Imported", len(self.story_map.epics) + 1)
            self.story_map.epics.append(self.epic)
        sub = self.adapter.epic_class(self.epic.name, len(self.epic.epics) + 1)
        self.epic.epics.append(sub)
        self.sub_epics.append(sub)
        return sub


class OutlineLines:
    """The lines a node of an outline story map was read with: the line that heads it, and the lines under it up to the
    next outline line, which hold its description. A node written back unchanged is written as read, so a story map
    laid out by hand keeps every line an edit does not touch."""

    def __init__(self, heading: str = "") -> None:
        self.heading = heading
        self.lines: List[str] = []
        self.description = ""
        # Where its epic's estimate line was read among its lines, under its own heading, where the person wrote it; none
        # when it was read elsewhere or the epic has none.
        self.estimate_at: Optional[int] = None
        # The story map's own lines after its last epic or story, such as a rule and a scope section: the document's,
        # not the description of the node read last, so they stay when that node is removed or moved.
        self.after: List[str] = []

    def take_after(self, last: "OutlineLines") -> None:
        """Take the lines of last, the node read last, from the first that opens a section of the document, with the
        blank lines above it, as the lines after the map's last node."""
        start = next((index for index, line in enumerate(last.lines) if _DOCUMENT_SECTION.match(line)), None)
        if start is None:
            return
        while start > 0 and not last.lines[start - 1].strip():
            start -= 1
        self.after, last.lines = last.lines[start:], last.lines[:start]

    def read_from(self, node: "StoryNode") -> None:
        """Give node the description its lines hold, an epic's estimate line aside, and keep that description as read."""
        self.description = "\n".join(line for at, line in enumerate(self._own) if at != self.estimate_at).strip()
        node.description_text = self.description

    @property
    def _own(self) -> List[str]:
        """Its lines up to a section a person wrote beside it (``opens_section_beside``)."""
        return self.lines[:next((at for at, line in enumerate(self.lines) if self.heading and opens_section_beside(line, self.heading)), len(self.lines))]

    def written(self, node: "StoryNode", heading: Optional[str]) -> List[str]:
        """The heading, as read while it says what heading says, the links it was written with aside; then the lines
        under it (``_under``). No heading for the story map, which has none."""
        under = self._under(node)
        if heading is None:
            return under
        if unlink(self.heading).strip() == heading:
            return [self.heading, *under]
        return [self._linked(heading), *under]

    def _under(self, node: "StoryNode") -> List[str]:
        """The lines under its heading: as read while node's description is unchanged; else its epic's estimate when it
        was read here, then node's description (``described``), ending as its lines ended (``ending_as_read``), and the
        sections beside it as read."""
        if node.description_text == self.description:
            return self.lines
        estimate = ["", estimate_line(node.estimate)] if self.estimate_at is not None and node.estimate else []
        own = self._own
        return [*ending_as_read([*estimate, *described(node.description_text)], own), *self.lines[len(own):]]

    def _linked(self, heading: str) -> str:
        """heading with the link the heading read carried around its name, when it carried one and heading says the
        same words around it: a renamed story keeps its link to its scenarios file, at the heading that names it there
        under its new name (``_anchor_renamed``)."""
        read = self.heading.strip()
        links = list(LINK.finditer(read))
        if len(links) != 1:
            return heading
        link = links[0]
        before, after = unlink(read[:link.start()]), unlink(read[link.end():])
        if not heading.startswith(before) or not heading.endswith(after) or len(heading) <= len(before) + len(after):
            return heading
        name = heading[len(before):len(heading) - len(after)]
        return f"{read[:link.start()]}[{name}]({_anchor_renamed(link.group(2), link.group(1), name)}){read[link.end():]}"


def _anchor_renamed(target: str, old: str, new: str) -> str:
    """target, a link a heading named old carried, leading to the heading that names it new: an anchor that names the
    heading by old, such as ``#story-trace-story`` for ``Story: Trace Story``, names it by new, which the rename writes
    on that heading too, so the link does not lead to a heading no longer there (card 13ae4a805e89); the number GitHub
    gives a second heading of one name (``-1``) is kept. Any other target is as it was."""
    file, hash_mark, anchor = target.partition("#")
    words = heading_anchor(old)
    named = re.fullmatch(rf"(?P<head>.*?){re.escape(words)}(?P<number>-\d+)?", anchor) if hash_mark and words else None
    if named is None:
        return target
    return f"{file}#{named.group('head')}{heading_anchor(new)}{named.group('number') or ''}"


class ReplacedOutline:
    """The outline story map a render writes over, read as it is before the render. A format that holds no words under
    a heading, such as a drawing, hands back a map without them; each node of that map takes the lines the replaced
    map's node it writes again was read with: the epic or story at the same place under the same parent, whatever the
    drawing names it (``SamePlaces``), so a description, a story's link to its scenarios file
    and the lines after the last story come back as the person wrote them. The sections after the map, such as a scope
    boundary, are the replaced map's own lines (``OutlineLines.after``), not the node read last's, so a card a person
    drags after that node in the drawing is written above them, not below."""

    def __init__(self, replaced: "MarkdownStoryMap") -> None:
        self._map = replaced
        self._epics = SamePlaces(*_epic_places(replaced))
        self._stories = SamePlaces(*_story_places(replaced))

    def lend_to(self, story_map: "MarkdownStoryMap") -> None:
        """Give story_map, and each of its epics and stories read with no lines of its own, the lines of the replaced
        map's node it writes again, each replaced node lending once, in map order. A map read with no lines of its own,
        as from a drawing, takes the replaced map's lines, the sections after its last node among them."""
        self._lend(self._map, story_map)
        for held, (nodes, places) in ((self._epics, _epic_places(story_map)), (self._stories, _story_places(story_map))):
            for node, place in zip(nodes, places):
                if (read := held.of(node, place)) is not None:
                    self._lend(read, node)

    def _lend(self, read: "StoryNode", node: "StoryNode") -> None:
        """Give node the lines read was read with; a node at read's place under another name, renamed in the format it
        was read from, writes read's heading again in its new words (``RewrittenLines``), since a rename is a move."""
        if node.outline is not None or read.outline is None:
            return
        if node.name != read.name:
            RewrittenLines.note(read.outline.heading)
        node.outline = read.outline
        if not node.description_text.strip():
            node.description_text = read.outline.description


def _epic_places(story_map: "MarkdownStoryMap") -> tuple[list, list[tuple]]:
    """Each epic of story_map at any depth beside its place: its path of indexes down the map."""
    return tree_places(story_map.epics, lambda epic: epic.epics)


def _story_places(story_map: "MarkdownStoryMap") -> tuple[list, list[tuple]]:
    """Each story of story_map beside its place: the place of the epic holding it, then its index there."""
    stories: list = []
    places: list[tuple] = []
    for epic, place in zip(*_epic_places(story_map)):
        for index, story in enumerate(epic.stories):
            stories.append(story)
            places.append((*place, "story", index))
    return stories, places


def described(description: str) -> List[str]:
    """A description as the lines under a heading: between blank lines, none when there is none."""
    return ["", *description.splitlines(), ""] if description.strip() else []


def described_under(description: str, under: List[str]) -> List[str]:
    """The lines under a heading that held under, now saying description: under as read while it says it, else the
    description between blank lines (``described``), ending as under ended (``ending_as_read``)."""
    if description.strip() == "\n".join(under).strip():
        return under
    return ending_as_read(described(description), under)


def ending_as_read(lines: List[str], read: List[str]) -> List[str]:
    """lines, written under a heading in place of read, ending with the blank lines read ended with, so the heading
    after them, or the end of the file, keeps its spacing."""
    return [*without_blank_end(lines), *[""] * (len(read) - len(without_blank_end(read)))]


class OutlineMapReading(MapReading):
    """A story map written as an outline: `(E)` epics and `(S)` stories, nested by their `#` marks, each story's
    evidence labels below it, and an epic's estimate as a `* approx` line. The lines under a heading are the description of
    the epic or story it heads, and the lines before the first epic the story map's own; each node keeps the lines it
    was read with (``outline``)."""

    def __init__(self, adapter: "MarkdownStoryMap", file: str) -> None:
        super().__init__(adapter, file)
        self.story = None
        self.described = self.story_map
        # The lines that write an epic's estimate, counted from 0 (``estimate_places``).
        self._estimates: Set[int] = set()
        # The line being read, counted from 0.
        self._at = 0

    def read(self, lines: List[str]) -> "MarkdownStoryMap":
        """The story map the lines write, every line kept by the node it is under, blank lines too."""
        self.story_map.outline = OutlineLines()
        self._estimates = set(estimate_places(lines).values())
        for number, line in enumerate(lines, start=1):
            self._at = number - 1
            self._take(number, line)
            self._read_line()
        if self.described is not self.story_map:
            self.story_map.outline.take_after(self.described.outline)
        for node in [self.story_map, *self.story_map.descendants.epics(), *self.story_map.descendants.stories()]:
            node.outline.read_from(node)
        return self.story_map

    def read_one(self, lines: List[str]) -> Optional["StoryNode"]:
        """The one epic or story lines write, its heading first and the lines under it after, read as a read of the
        whole map reads it at its level: under an epic no line writes, which holds it as the map would hold it under
        its parent. None when the first line heads no epic or story. A reading reads one node once (``read_node``)."""
        if not is_outline(lines[:1]):
            return None
        holder = self.adapter.epic_class("", 0)
        self.epic = holder
        self.story_map.outline = OutlineLines()
        self._estimates = set(estimate_places(lines).values())
        for number, line in enumerate(lines, start=1):
            self._at = number - 1
            self._take(number, line)
            self._read_line()
        read = next(iter([*holder.epics, *holder.stories, *self.story_map.epics]), None)
        if read is None or read.outline is None:
            return None
        read.outline.read_from(read)
        return read

    def _read_line(self) -> None:
        under = self.described
        if (self._accept_epic() or self._accept_story()) and self.described is not under:
            self.described.outline = OutlineLines(self.line)
        elif self.described is under:
            self._read_under(self._accept_estimate())

    def _read_under(self, estimated: bool) -> None:
        """Keep this line among the lines of the node read last: an epic's estimate only under its own heading, where
        the person wrote it, the epic's estimate then read there."""
        if estimated and self.described is not self._estimate_holder:
            return
        if estimated:
            self.described.outline.estimate_at = len(self.described.outline.lines)
        self.described.outline.lines.append(self.line)
        self._accept_evidence()

    def _open_epic(self, name: str) -> None:
        super()._open_epic(name)
        self.described = self.epic

    def _open_sub_epic(self, name: str, depth: int) -> None:
        super()._open_sub_epic(name, depth)
        self.described = self.sub_epics[-1]

    def _story(self, name: str, parent: "StoryNode", story_type: StoryType = StoryType.USER) -> "StoryNode":
        self.described = super()._story(name, parent, story_type)
        return self.described

    def _accept_epic(self) -> bool:
        match = _OUTLINE_EPIC_PATTERN.match(self.raw)
        if match is None:
            return False
        depth, name = self._outline_depth(match), strip_backticks(unlink(match.group("name")))
        self.story = None
        if depth <= 0:
            self._open_epic(name)
        elif self.epic is not None:
            self._open_sub_epic(name, depth)
        return True

    def _accept_story(self) -> bool:
        match = _OUTLINE_STORY_PATTERN.match(self.raw)
        if match is None or self.epic is None:
            return False
        parent_depth = self._outline_depth(match) - 1
        if match.group("marks") or parent_depth <= 0:
            while len(self.sub_epics) > max(parent_depth, 0):
                self.sub_epics.pop()
        actor, name = self._actor_and_name(match.group("name"))
        self.story = self._story(name, self.sub_epics[-1] if self.sub_epics else self.epic, StoryType.from_mark(match.group("kind")))
        if actor:
            self.story.actors = actors_in(actor)
        return True

    def _outline_depth(self, match: "re.Match") -> int:
        """Depth of an (E) or (S) outline line: one less than its ``#`` count, top-level epic 0. A line with no ``#``
        takes its depth from the old four-space indent."""
        marks = match.group("marks")
        return len(marks) - 1 if marks else len(match.group("indent")) // _OUTLINE_INDENT

    def _accept_evidence(self) -> None:
        """Record the Observed, Inferred, or Intended labels written in the lines under a story heading."""
        if self.story is None:
            return
        evidence = self.story.evidence
        for label in (with_evidence or ending for with_evidence, ending in _EVIDENCE_LABEL.findall(self.raw)):
            if label.lower() not in evidence:
                evidence.append(label.lower())

    def _actor_and_name(self, raw_text: str) -> tuple[str, str]:
        raw_text = unlink(raw_text)
        if "-->" not in raw_text:
            return "", strip_backticks(raw_text)
        actor, name = raw_text.split("-->", 1)
        return strip_backticks(actor), strip_backticks(name)

    def _accept_estimate(self) -> bool:
        """Whether this line writes the estimate of the epic it is under (``estimate_places``), which then takes it."""
        holder = self._estimate_holder
        if holder is None or self._at not in self._estimates:
            return False
        holder.estimate = estimate_on(self.raw)
        return True

    @property
    def _estimate_holder(self) -> Optional["Epic"]:
        """The epic an estimate line read now estimates: the sub-epic read last, else the epic."""
        return self.sub_epics[-1] if self.sub_epics else self.epic
