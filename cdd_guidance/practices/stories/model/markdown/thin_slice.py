"""The thin slice a markdown story map keeps its increments in (`thin-slice.md` beside it): `### Increment 1: Name`
headings in order, each with its outcome and slicing notes, then the stories it delivers as `- *Story*` bullets, and, for an increment that changes existing behaviour,
the stories it retires as bullets under **Stories this increment retires:**.

A thin slice is written back as it was read: every line an edit does not touch stays as written, so one laid out by hand
can be edited through the story map."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence

from harness.graph.file_lines import text_at
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten

from cdd_guidance.practices.stories.model.markdown.map_reading import described
from cdd_guidance.practices.stories.model.markdown.markup import strip_markup
from cdd_guidance.practices.stories.model.story_map_files import NEW_THIN_SLICE_FILE, StoryMapFiles, path_from, source_at
from cdd_guidance.practices.stories.model.story_map import Increment, Story, StoryMap

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from harness.graph.location import Location

_INCREMENT_H3 = re.compile(r"^###\s+Increment\s+(\d+)\s*:\s*(.+?)\s*$", re.IGNORECASE)
_KV_OUTCOME = re.compile(r"^\*\*Outcome\s*:\*\*\s*(.+)$", re.IGNORECASE)
_KV_SLICING = re.compile(r"^\*\*Slicing\s+notes\s*:\*\*\s*(.+)$", re.IGNORECASE)
_KV_STORIES = re.compile(r"^\*\*Stories(?:\s+in\s+this\s+increment)?\s*:?\*\*", re.IGNORECASE)
_KV_RETIRES = re.compile(r"^\*\*Stories\s+this\s+increment\s+retires\s*:?\*\*", re.IGNORECASE)
_KV_DECISION = re.compile(r"^\*\*Decision\s+prompt\s*:\*\*\s*(.+)$", re.IGNORECASE)
_BULLET = re.compile(r"^\s*[-*]\s+(.+)$")
# A bullet that names its story in emphasis and says more after it: `*Submit Order* (partly built: ...)`.
_NAMED_WITH_NOTE = re.compile(r"^(\*{1,2}|_)(?P<name>.+?)\1(?=\s|$)")
_STORIES_LABEL = "**Stories in this increment:**"
_RETIRES_LABEL = "**Stories this increment retires:**"
# A heading as high as an increment's or higher, which ends the increment above it when it heads none itself.
_SECTION_HEADING = re.compile(r"^#{1,3}\s+\S")
_FENCE = "```"
_NEW_THIN_SLICE = ["# Thin slicing", "", "## Increments", ""]


def increment_headings(lines: Sequence[str]) -> List[Optional["re.Match"]]:
    """The heading of the increment each of lines, those of a thin slice, is written under, its own heading line among
    them; none for a line of no increment. An increment ends at the next heading as high as its own or higher, so a
    section a person wrote after it, such as `## What is next`, is the thin slice's own, and no edit of the increment
    touches it. A `#` in a fenced block heads nothing."""
    under: List[Optional["re.Match"]] = []
    heading, fenced = None, False
    for raw in lines:
        line = raw.strip()
        if line.startswith(_FENCE):
            fenced = not fenced
        elif not fenced and _SECTION_HEADING.match(line):
            heading = _INCREMENT_H3.match(line)
        under.append(heading)
    return under


class IncrementLines:
    """The lines one increment was read with: its heading, the name and number it said, the lines that describe it (its outcome and slicing notes),
    the label above its stories, each story bullet as written with the story it named (none for a name the story map
    does not hold) and that story's name then, and the lines after them."""

    def __init__(self, heading: str, name: str, number: int) -> None:
        self.heading = heading
        self.said = (name, number)
        self.described: List[str] = []
        self.above: List[str] = []
        self.bullets: List[tuple] = []
        self.below: List[str] = []

    @property
    def description(self) -> str:
        return "\n".join(self.described).strip()


class MarkdownIncrement(Increment):
    """An increment of a thin slice; one read from a thin slice keeps the lines it was read with (``lines``). An edit
    renders it through the markdown adapter (*PersistentNode* ``_span_rendered``): its span is its heading and the lines
    under it, read as the thin slice reads an increment and written as it writes one, numbered as read."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.lines: Optional[IncrementLines] = None

    def span_lines(self, texts: "FileTexts", place: "Optional[Location]") -> NodeLines:
        """Its heading and the lines under it in the thin slice, at place, else where it is read from."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: List[str], adapter: type) -> Optional["MarkdownIncrement"]:
        """The increment its span, lines, writes, read as the thin slice reads it; each story bullet is kept as written,
        since the span holds no story of the map; none when the first line heads no increment."""
        read = _ThinSliceReading(StoryMap(), "").read(lines)
        return read[0] if read and _INCREMENT_H3.match(lines[0].strip()) else None

    def span_render(self, read: "MarkdownIncrement") -> List[str]:
        """read as the thin slice writes it, at the number it was read with."""
        return read.thin_slice_lines(read.lines.said[1])

    def span_edited(self, read: "MarkdownIncrement", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: a rename."""
        if operation != "rename":
            raise OwnLinesNotWritten(self, operation)
        read.name = arguments["name"]

    def thin_slice_lines(self, number: int) -> List[str]:
        """This increment as the thin slice writes it, numbered number: as read where it is unchanged."""
        heading = f"### Increment {number}: {self.name}"
        if self.lines is None:
            return [heading, *(described(self.description_text) or [""]), _STORIES_LABEL, "", *map(self._bullet, self.stories), ""]
        lines = self.lines
        bullets = self._bullets()
        # The first story of an increment read with none sits apart from the label above it.
        apart = [""] if bullets and not lines.bullets and lines.above[-1:] != [""] else []
        kept = lines.heading if lines.said == (self.name, number) else heading
        return [kept, *self._description_lines(), *lines.above, *apart, *bullets, *lines.below]

    def _description_lines(self) -> List[str]:
        """Its description as read while unchanged, else as it says now."""
        if self.description_text == self.lines.description:
            return self.lines.described
        return described(self.description_text) or [""]

    def _bullets(self) -> List[str]:
        """Each bullet as read, its story renamed where the map renamed it, a bullet naming no story of the map kept as
        written; a story added since follows them."""
        delivered = {id(story) for story in self.stories}
        written = [self._bullet_as_read(*bullet) for bullet in self.lines.bullets if bullet[1] is None or id(bullet[1]) in delivered]
        shown = {id(story) for _, story, _ in self.lines.bullets}
        return written + [self._bullet(story) for story in self.stories if id(story) not in shown]

    def _bullet_as_read(self, raw: str, story: Optional[Story], name: str) -> str:
        """A bullet as it was written, while it names no story of the map or its story keeps the name it was read with;
        a renamed story's bullet takes the new name and keeps what it said after the old one."""
        if story is None or story.name == name:
            return raw
        return raw.replace(f"*{name}*", f"*{story.name}*", 1) if f"*{name}*" in raw else self._bullet(story)

    def _bullet(self, story: Story) -> str:
        return f"- *{story.name}*"


class ThinSlice:
    """The thin slice file one markdown story map keeps its increments in, with the lines it was read with: those above
    its first increment, the sections a person wrote after each increment as read, the number its first increment
    carries, and its text then."""

    def __init__(self, path: Path, reading: "_ThinSliceReading", text: str) -> None:
        """The thin slice at path as reading read text, the file then; text is empty for a thin slice not written yet."""
        self.path = path
        self.above = reading.above
        self.after = reading.after
        self.first_number = reading.first_number
        self.text_as_read = text

    @classmethod
    def from_folder(cls, folder: Path, story_map: StoryMap, project: Path) -> "ThinSlice":
        """The thin slice in folder (``StoryMapFiles.thin_slicing``), its increments read onto story_map, each delivering
        story_map's own stories and naming its file from project; a new `thin-slice.md` in folder when it holds none."""
        found = StoryMapFiles(folder).thin_slicing()
        path = found if found is not None else Path(folder) / NEW_THIN_SLICE_FILE
        text = text_at(found) if found is not None else ""
        reading = _ThinSliceReading(story_map, path_from(Path(project).resolve(), path))
        for increment in reading.read(text.splitlines() if found is not None else list(_NEW_THIN_SLICE)):
            story_map.increments.append(increment)
        return cls(path, reading, text)

    def text(self, increments: List[MarkdownIncrement]) -> str:
        """The thin slice delivering increments: its lines above them, then each increment in order, one added since
        apart from the one before it. The sections after an increment as read stay where they stood, after as many
        increments as read, an increment added since written above them."""
        body: List[str] = []
        after = list(self.after)
        held: List[str] = []
        for index, increment in enumerate(increments):
            if increment.lines is not None:
                body.extend(held)
                held = after.pop(0) if after else []
            if increment.lines is None and body[-1:] not in ([], [""]):
                body.append("")
            body.extend(increment.thin_slice_lines(self.first_number + index))
        for section in (held, *after):
            body.extend([""] if section and body[-1:] not in ([], [""]) else [])
            body.extend(section)
        return "\n".join([*self.above, *body]).rstrip("\n") + "\n"


def headings_at(lines: Sequence[str]) -> List[int]:
    """The place of each increment's heading among lines, those of a thin slice, counted from 0."""
    under = increment_headings(lines)
    return [at for at, heading in enumerate(under) if heading is not None and (at == 0 or under[at - 1] is not heading)]


class _IncrementPlace:
    """Where one increment is written in a thin slice's lines: the name its heading says, the line of the label above
    its stories (none when it has none), and the line of each story bullet with the story it names."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.label: Optional[int] = None
        self.bullets: List[tuple] = []
        # The line of the label above the stories it retires, none when it has none, and each of their bullets.
        self.retires: Optional[int] = None
        self.retired: List[tuple] = []

    def is_written_for(self, increment: Increment) -> bool:
        """Whether the heading is increment's: it says increment's name, which is unique among the increments, as
        its path is."""
        return increment.name == self.name


class NumberedIncrements:
    """*NumberedIncrements* is the text of a thin slice with each increment's heading numbered in the order the headings
    are written, given the numbers they carry from the lowest up, every other line as it was: an increment moved by
    moving its lines leaves its number behind, and the thin slice reads its increments in the order they are written. A
    number no heading carries, such as that of an increment merged into another, stays unused, so a heading never takes
    a number the file's notes still name another increment by."""

    _NUMBER = re.compile(r"(Increment\s+)\d+", re.IGNORECASE)

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines(keepends=True)

    def numbered(self) -> str:
        headed = headings_at(self._lines)
        if not headed:
            return "".join(self._lines)
        numbers = sorted(int(_INCREMENT_H3.match(self._lines[at].strip()).group(1)) for at in headed)
        lines = list(self._lines)
        for at, number in zip(headed, numbers):
            lines[at] = self._NUMBER.sub(lambda found: f"{found.group(1)}{number}", lines[at], count=1)
        return "".join(lines)


class DeliveredLines:
    """*DeliveredLines* is the text of a thin slice with one story's delivery changed by writing only its bullet lines:
    the story's bullet taken out of each increment that no longer delivers it, and one added after the last story
    bullet of the increment it is given to, or under the label above its stories when it delivers none yet. Every
    other line stays as it was, so an increment edit writes what changed instead of writing the whole thin slice and
    story map again, and it is made on the thin slice as it is now, whatever map the edit was shown. An increment is
    found by its name; a bullet by the story it names."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines(keepends=True)
        self._places = self._read()

    def delivered(self, story: str, increment: Increment) -> Optional[str]:
        """The text with the story called story delivered by increment and by no other increment; none when the thin
        slice does not write increment once, with a label above its stories."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        taken = {at for other in self._places if other is not place for at, named in other.bullets if named == story}
        added = None if story in [named for _, named in place.bullets] else self._added_at(place, story)
        return self._text(taken, added)

    def undelivered(self, story: str, increment: Increment) -> Optional[str]:
        """The text with the story called story no longer delivered by increment; none when the thin slice does not
        write increment once."""
        place = self._place_of(increment)
        if place is None:
            return None
        return self._text({at for at, named in place.bullets if named == story}, None)

    def renamed(self, story: str, name: str) -> Optional[str]:
        """The text with each bullet naming the story called story naming it name instead, the rest of the bullet as it
        was; none when no bullet names it."""
        named = {at for place in self._places for at, each in place.bullets if each == story}
        if not named:
            return None
        lines = list(self._lines)
        for at in named:
            cut = lines[at].rfind(story)
            lines[at] = lines[at][:cut] + name + lines[at][cut + len(story):]
        return "".join(lines)

    def retired(self, increment: Increment, taken: str, put: str) -> Optional[str]:
        """The text with increment retiring the story called put, and no longer the one called taken, either of them
        empty: its bullet under the label above the stories it retires, which is written below the stories it delivers
        for its first and taken out with its last; none when the thin slice does not write increment once."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        lines = [line if line.endswith("\n") else line + "\n" for line in self._lines]
        names = [name for _, name in place.retired]
        wanted = [put if name == taken and put else name for name in names if name != taken or put]
        wanted = [*wanted, *([put] if put and put not in wanted else [])]
        written = [f"- *{name}*\n" for name in dict.fromkeys(wanted)]
        if place.retires is not None:
            first = place.retired[0][0] if place.retired else place.retires + 1
            last = place.retired[-1][0] + 1 if place.retired else first
            if written:
                return "".join([*lines[:first], *written, *lines[last:]])
            start = place.retires
            while start > 0 and not lines[start - 1].strip():
                start -= 1
            return "".join([*lines[:start], *lines[last:]])
        if not written:
            return "".join(lines)
        at = place.bullets[-1][0] + 1 if place.bullets else place.label + 1
        return "".join([*lines[:at], "\n", f"{_RETIRES_LABEL}\n", "\n", *written, *lines[at:]])

    def ordered(self, increment: Increment, stories: List[str]) -> Optional[str]:
        """The text with increment delivering stories, in that order, and no other increment delivering one of them: each
        bullet it has kept as it is written, in its new place; none when the thin slice does not write increment once
        with a label above its stories."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        lines = [line if line.endswith("\n") else line + "\n" for line in self._lines]
        held = {name: lines[at] for at, name in place.bullets}
        written = [held.get(name, f"- *{name}*\n") for name in stories]
        gone = {at for other in self._places if other is not place for at, name in other.bullets if name in stories}
        gone |= {at for at, _ in place.bullets}
        first = place.bullets[0][0] if place.bullets else self._added_at(place, "")[0]
        kept: List[str] = []
        for at, line in enumerate([*lines, ""]):
            kept.extend(written if at == first else [])
            kept.extend([] if at in gone else [line])
        return "".join(kept)

    def _place_of(self, increment: Increment) -> Optional[_IncrementPlace]:
        found = [place for place in self._places if place.is_written_for(increment)]
        return found[0] if len(found) == 1 else None

    def _added_at(self, place: _IncrementPlace, story: str) -> tuple:
        """Where the bullet of the story called story goes in place, and the lines it is written as: after the last
        bullet, else after the blank line below the label, or apart from the label when none follows it."""
        bullet = f"- *{story}*\n"
        if place.bullets:
            return place.bullets[-1][0] + 1, [bullet]
        after = place.label + 1
        if after < len(self._lines) and not self._lines[after].strip():
            return after + 1, [bullet]
        return after, ["\n", bullet]

    def _text(self, taken: set, added: Optional[tuple]) -> str:
        """The lines with those at taken left out and, when added names a line, its lines written before it."""
        at, written = added if added is not None else (-1, [])
        lines = [line if line.endswith("\n") else line + "\n" for line in self._lines]
        kept: List[str] = []
        for index, line in enumerate([*lines, ""]):
            kept.extend(written if index == at else [])
            kept.extend([] if index in taken else [line])
        return "".join(kept)

    def _read(self) -> List[_IncrementPlace]:
        places: List[_IncrementPlace] = []
        in_stories = False
        headed, under = headings_at(self._lines), increment_headings(self._lines)
        for at, raw in enumerate(self._lines):
            if at in headed:
                places.append(_IncrementPlace(strip_markup(under[at].group(2))))
                in_stories = False
            elif under[at] is not None:
                in_stories = self._read_line(raw, at, places[-1], in_stories)
        return places

    def _read_line(self, raw: str, at: int, place: _IncrementPlace, in_stories: bool) -> bool:
        """Note a story bullet or the label above the stories on line at of place; whether its stories go on below."""
        bullet = _BULLET.match(raw) if in_stories else None
        if bullet is not None:
            place.bullets.append((at, _story_name(bullet.group(1))))
            return True
        if in_stories and not raw.strip() and not place.bullets:
            return True
        if place.label is None and _KV_STORIES.match(raw.strip()):
            place.label = at
            return True
        self._read_retired(raw, at, place)
        return False

    def _read_retired(self, raw: str, at: int, place: _IncrementPlace) -> None:
        """Note the label above the stories place retires, or one of their bullets, on line at."""
        if _KV_RETIRES.match(raw.strip()):
            place.retires = at
        elif place.retires is not None and _BULLET.match(raw):
            place.retired.append((at, _story_name(_BULLET.match(raw).group(1))))


def _story_name(named: str) -> str:
    """The story a bullet names: its emphasized words when it says more after them, else the whole bullet."""
    emphasized = _NAMED_WITH_NOTE.match(named.strip())
    return strip_markup(emphasized.group("name")) if emphasized else strip_markup(named)


class _ThinSliceReading:
    """One read of a thin slice's lines onto a story map: the lines above its first increment, the increments read, and
    whether the stories of the last one are being read."""

    def __init__(self, story_map: "StoryMap", file: str) -> None:
        self.story_map = story_map
        self.file = file
        self.above: List[str] = []
        # For each increment read, the sections written after it, up to the next increment.
        self.after: List[List[str]] = []
        self.first_number = 1
        self.increments: List[MarkdownIncrement] = []
        self.in_stories = False
        self.in_retires = False
        # The map's stories by name, taken once: reading a thin slice adds increments, never stories.
        self._stories_by_name: Optional[Dict[str, "Story"]] = None

    def read(self, lines: List[str]) -> List[MarkdownIncrement]:
        headed, under = headings_at(lines), increment_headings(lines)
        for at, raw in enumerate(lines):
            if at in headed:
                self._open(raw, under[at], at + 1)
            elif under[at] is not None:
                self._read_line(raw, self.increments[-1])
            elif self.increments:
                self.after[-1].append(raw)
            else:
                self.above.append(raw)
        self._close()
        return self.increments

    def _open(self, raw: str, heading: "re.Match", number: int) -> None:
        """An increment, headed on this line; the one before it is read to its end."""
        self._close()
        if not self.increments:
            self.first_number = int(heading.group(1))
        name = strip_markup(heading.group(2))
        increment = MarkdownIncrement(name, len(self.increments) + 1)
        increment.source = source_at(self.file, number)
        increment.lines = IncrementLines(raw, name, self.first_number + len(self.increments))
        self.increments.append(increment)
        self.after.append([])
        self.in_stories = False
        self.in_retires = False

    def _close(self) -> None:
        """Give the increment read last the description its lines hold."""
        if self.increments:
            self.increments[-1].description_text = self.increments[-1].lines.description

    def _read_line(self, raw: str, increment: MarkdownIncrement) -> None:
        lines = increment.lines
        bullet = _BULLET.match(raw) if self.in_stories else None
        if bullet is not None:
            self._read_bullet(raw, bullet.group(1), increment)
        elif lines.bullets:
            self.in_stories = False
            lines.below.append(raw)
            self._read_retired(raw, increment)
        elif self.in_stories and not raw.strip():
            lines.above.append(raw)
        else:
            self.in_stories = self._read_field(raw.strip(), increment)
            (lines.above if self.in_stories or lines.above else lines.described).append(raw)

    def _read_bullet(self, raw: str, named: str, increment: MarkdownIncrement) -> None:
        """A story bullet: the increment delivers the map's story of that name; a name the map lacks is kept as written."""
        story = self._story_named(named)
        found = [story] if story is not None else []
        increment.lines.bullets.append((raw, found[0] if found else None, found[0].name if found else ""))
        increment.stories.extend(found)

    def _read_retired(self, raw: str, increment: MarkdownIncrement) -> None:
        """A line after the stories it delivers: the label above the stories it retires, or one of their bullets, which
        retires the map's story of that name. The line itself stays as written below its stories."""
        if _KV_RETIRES.match(raw.strip()):
            self.in_retires = True
            return
        bullet = _BULLET.match(raw) if self.in_retires else None
        if bullet is None:
            self.in_retires = self.in_retires and not raw.strip().startswith("**")
            return
        story = self._story_named(bullet.group(1))
        if story is not None:
            increment.retires.append(story)

    def _story_named(self, named: str) -> Optional["Story"]:
        """The map's story a bullet names, if the map holds one."""
        if self._stories_by_name is None:
            self._stories_by_name = self.story_map.descendants.stories_by_name()
        return self._stories_by_name.get(_story_name(named))

    def _read_field(self, stripped: str, increment: MarkdownIncrement) -> bool:
        """Keep the outcome, slicing notes or decision prompt the line gives increment; true when the line is the label
        its stories follow."""
        if match := _KV_OUTCOME.match(stripped):
            increment.outcome = strip_markup(match.group(1))
        elif match := _KV_SLICING.match(stripped):
            increment.slicing_notes = strip_markup(match.group(1))
        elif match := _KV_DECISION.match(stripped):
            increment.decision_prompt = strip_markup(match.group(1))
        return bool(_KV_STORIES.match(stripped))
