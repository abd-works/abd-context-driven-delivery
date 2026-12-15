"""The thin slice a markdown story map keeps its increments in (`thin-slice.md` beside it): `### Increment 1: Name`
headings in order, each with its outcome and slicing notes, then the stories it delivers as `- *Story*` bullets, and, for an increment that changes existing behaviour,
the stories it retires as bullets under **Stories this increment retires:**.

A thin slice is written back as it was read: every line an edit does not touch stays as written, so one laid out by hand
can be edited through the story map."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Set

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


def _said_under(raw: str, bullet: str) -> bool:
    """Whether raw is said under bullet, a story's: a line set in further than it, such as a bullet of its own or the
    rest of a long one, which names no story."""
    return bool(raw.strip()) and len(raw) - len(raw.lstrip()) > len(bullet) - len(bullet.lstrip())


class IncrementLines:
    """The lines one increment was read with: its heading, the name and number it said, the lines that describe it (its outcome and slicing notes),
    the label above its stories, each line of their list as written, a bullet with the story it named (none for a name the
    story map does not hold) and that story's name then, and any other line, said under a bullet or parting two, with no
    name at all; and the lines after them."""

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
        written: List[str] = []
        is_left_out = False
        for raw, story, name in self.lines.bullets:
            # What is said under a bullet, and the blank line after it, go with it.
            is_left_out = is_left_out if name is None else story is not None and id(story) not in delivered
            if not is_left_out:
                written.append(self._bullet_as_read(raw, story, name))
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


class IncrementLists:
    """*IncrementLists* are the lists of stories one increment of a thin slice writes: the one it delivers, under its
    ``**Stories in this increment:**`` label, and the one it retires. It says which lines are a story's, for a read and
    an edit alike: the line of each bullet with the story it names, and the lines said under it (``said_at``). A list
    goes on over blank lines, as one with a blank line between its stories does, up to the first line that is neither a
    bullet nor said under one."""

    def __init__(self, name: str, lines: Sequence[str], written_on: Sequence[int]) -> None:
        """The lists of the increment its heading calls name, among lines, a thin slice's; written_on are the places of
        the lines under its heading."""
        self.name = name
        # The line of the label above each list, none when it has none, and each bullet's line with the story it names.
        self.label: Optional[int] = None
        self.bullets: List[tuple] = []
        self.retires: Optional[int] = None
        self.retired: List[tuple] = []
        self._lines = lines
        self._said: Dict[int, List[int]] = {}
        self._listing: Optional[List[tuple]] = None
        for at in written_on:
            self._read_line(lines[at], at)

    def is_written_for(self, increment: Increment) -> bool:
        """Whether the heading is increment's: it says increment's name, which is unique among the increments, as
        its path is."""
        return increment.name == self.name

    def said_at(self, at: int) -> List[int]:
        """The lines of the story bullet at line at: its own, and those said under it, with the blank lines among them."""
        return self._said[at]

    def parted_at(self, at: int) -> List[int]:
        """The blank lines that part the story bullet at line at from the next of its list, or, for the last, from the one
        before it."""
        listed = self.bullets if any(each == at for each, _ in self.bullets) else self.retired
        places = [each for each, _ in listed]
        index = places.index(at)
        if index + 1 < len(places):
            return list(range(self._said[at][-1] + 1, places[index + 1]))
        return list(range(self._said[places[index - 1]][-1] + 1, at)) if index else []

    def _read_line(self, raw: str, at: int) -> None:
        """Note a bullet of the list being read on line at, or a label that opens one: the label above the stories it
        delivers, or the one above those it retires."""
        listed = self._listing
        if listed is not None:
            if listed and _said_under(raw, self._lines[listed[0][0]]):
                last = listed[-1][0]
                self._said[last] = list(range(last, at + 1))
                return
            if bullet := _BULLET.match(raw):
                listed.append((at, _story_name(bullet.group(1))))
                self._said[at] = [at]
                return
            if not raw.strip():
                return
            self._listing = None
        if self.label is None and _KV_STORIES.match(raw.strip()):
            self.label, self._listing = at, self.bullets
        elif _KV_RETIRES.match(raw.strip()):
            self.retires, self._listing = at, self.retired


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
    """*DeliveredLines* is the text of a thin slice with one story's delivery, or its retirement, changed by writing only
    its bullet: the story's bullet taken out of each increment that no longer delivers it, and put after the last story
    bullet of the increment it is given to, or under the label above its stories when it delivers none yet. Every
    other line stays as it was, so an increment edit writes what changed instead of writing the whole thin slice and
    story map again, and it is made on the thin slice as it is now, whatever map the edit was shown. An increment is
    found by its name; a bullet by the story it names, with the lines said under it (*IncrementLists*). What the edit
    took out of the thin slice is kept (``taken``), for its answer to say."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines(keepends=True)
        self._places = self._read()
        # The line number and text of each line of a story's bullet the edit took out and put nowhere else.
        self.taken: List[tuple] = []
        # Those that say more than the story's name.
        self.words_taken: List[tuple] = []

    def delivered(self, story: str, increment: Increment) -> Optional[str]:
        """The text with the story called story delivered by increment and by no other increment, the bullet another
        writes moved here with what it says; none when the thin slice does not write increment once, with a label above
        its stories."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        elsewhere = self._written_elsewhere(story, place)
        gone = {each for at in elsewhere for each in self._taken_with(at)}
        if story in [named for _, named in place.bullets]:
            self._note_taken([(at, story) for at in elsewhere])
            return self._written(gone, {})
        self._note_taken([(at, story) for at in elsewhere[1:]])
        bullet = self._bullet_lines(elsewhere[0]) if elsewhere else [f"- *{story}*\n"]
        return self._written(gone, dict([self._added_at(place.bullets, place.label, bullet)]))

    def _written_elsewhere(self, story: str, place: IncrementLists) -> List[int]:
        """The line of each bullet of story among the stories an increment other than the one at place delivers."""
        return [at for other in self._places if other is not place for at, named in other.bullets if named == story]

    def undelivered(self, story: str, increment: Increment) -> Optional[str]:
        """The text with the story called story no longer delivered by increment; none when the thin slice does not
        write increment once."""
        place = self._place_of(increment)
        if place is None:
            return None
        return self._written(self._gone_with(place.bullets, {story}), {})

    def removed(self, stories: Set[str]) -> Optional[str]:
        """The text with no bullet of stories, the names of stories that left the map: none an increment delivers, and
        none one retires, its label with its last; none when no bullet names one of them. The file ends with no blank line."""
        gone: Set[int] = set()
        for place in self._places:
            gone |= self._gone_with(place.bullets, stories) | self._gone_with(place.retired, stories, place.retires)
        return self._written(gone, {}).rstrip("\r\n") + "\n" if gone else None

    def renamed(self, story: str, name: str) -> Optional[str]:
        """The text with each bullet naming the story called story, as one an increment delivers or retires, naming it
        name instead, the rest of the bullet as it was; none when no bullet names it."""
        named = {at for place in self._places for at, each in (*place.bullets, *place.retired) if each == story}
        if not named or any(story not in self._lines[at] for at in named):
            return None
        return "".join(line.replace(story, name, 1) if at in named else line for at, line in enumerate(self._lines))

    def retired(self, increment: Increment, taken: str, put: str) -> Optional[str]:
        """The text with increment retiring the story called put, and no longer the one called taken, either of them
        empty: its bullet under the label above the stories it retires, which is written below the stories it delivers
        for its first and taken out with its last; none when the thin slice does not write increment once."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        return self._retired_at(place, taken, put)

    def _retired_at(self, place: IncrementLists, taken: str, put: str) -> str:
        """The text as ``retired`` writes it at place, each other bullet there as it was."""
        names = [name for _, name in place.retired]
        if put in names or not put:
            return self._written(self._gone_with(place.retired, {taken} - {put}, place.retires), {})
        bullet = [f"- *{put}*\n"]
        if taken in names:
            at = next(at for at, name in place.retired if name == taken)
            self._note_taken([(at, taken)])
            return self._written(set(place.said_at(at)), {at: bullet})
        if place.retires is not None:
            return self._written(set(), dict([self._added_at(place.retired, place.retires, bullet)]))
        at = place.said_at(place.bullets[-1][0])[-1] + 1 if place.bullets else place.label + 1
        return self._written(set(), {at: ["\n", f"{_RETIRES_LABEL}\n", "\n", *bullet]})

    def ordered(self, increment: Increment, stories: List[str], known: Set[str], given: str = "") -> Optional[str]:
        """The text with increment delivering stories, in that order: each bullet kept as it is written, in the place of
        the one that stood there, and a bullet that names none of known, the stories of the map, where it stands. given is
        the one of stories the edit gives it, whose bullet comes from the increment that delivered it before, and from
        every other that did; any other story listed in several increments stays listed there. None when the thin slice
        does not write increment once with a label above its stories."""
        place = self._place_of(increment)
        if place is None or place.label is None:
            return None
        listed = [(at, name) for at, name in place.bullets if name in known]
        held: Dict[str, int] = {}
        for at, name in listed:
            held.setdefault(name, at)
        elsewhere = self._written_elsewhere(given, place) if given and given not in held else []
        held.update({given: elsewhere[0]} if elsewhere else {})
        self._note_taken([(at, name) for at, name in listed if name not in stories or held[name] != at] + [(at, given) for at in elsewhere[1:]])
        written = [self._bullet_lines(held[name]) if name in held else [f"- *{name}*\n"] for name in stories]
        put = {at: lines for (at, _), lines in zip(listed, written)}
        gone = {each for at in put for each in place.said_at(at)} | {each for at in (*elsewhere, *(at for at, _ in listed[len(written):])) for each in self._taken_with(at)}
        for lines in written[len(listed):]:
            at, added = self._added_at(place.bullets, place.label, lines)
            put[at] = [*put.get(at, []), *added]
        return self._written(gone, put)

    def _gone_with(self, bullets: List[tuple], stories: Set[str], label: Optional[int] = None) -> Set[int]:
        """The lines that go when the bullets of bullets that name one of stories do: each with what is said under it;
        and label, the line above them when given, with the blank lines around it, once no bullet is left under it."""
        out = [at for at, name in bullets if name in stories]
        self._note_taken([(at, name) for at, name in bullets if name in stories])
        gone = {each for at in out for each in self._taken_with(at)}
        if label is not None and out and len(out) == len(bullets):
            start = label
            while start > 0 and not self._lines[start - 1].strip():
                start -= 1
            gone |= set(range(start, bullets[0][0]))
        return gone

    def _said_at(self, at: int) -> List[int]:
        """The lines of the story bullet at line at (*IncrementLists* ``said_at``)."""
        return self._list_at(at).said_at(at)

    def _taken_with(self, at: int) -> List[int]:
        """The lines that go with the story bullet at line at: its own, and the blank lines that part it from the next."""
        return [*self._said_at(at), *self._list_at(at).parted_at(at)]

    def _list_at(self, at: int) -> IncrementLists:
        return next(place for place in self._places if any(each == at for each, _ in (*place.bullets, *place.retired)))

    def _bullet_lines(self, at: int) -> List[str]:
        """The story bullet at line at as it is written, with what is said under it."""
        return [self._ended(self._lines[each]) for each in self._said_at(at)]

    def _note_taken(self, bullets: List[tuple]) -> None:
        """Keep each line of bullets, each the line of a story's bullet and that story's name, as one the edit takes
        out."""
        for at, name in bullets:
            for each in self._said_at(at):
                line = (each + 1, self._lines[each].rstrip())
                self.taken.append(line)
                if each != at or strip_markup(_BULLET.match(line[1]).group(1)) != name:
                    self.words_taken.append(line)

    def _place_of(self, increment: Increment) -> Optional[IncrementLists]:
        found = [place for place in self._places if place.is_written_for(increment)]
        return found[0] if len(found) == 1 else None

    def _added_at(self, bullets: List[tuple], label: int, written: List[str]) -> tuple:
        """Where written, the lines of a bullet, go in a list, bullets under label, and the lines they are written as:
        after the last bullet, apart from it as that one is from the one before it, else after the blank line below the label, or apart from the label when none follows it,
        and apart from a line that stands right below."""
        if bullets:
            last = bullets[-1][0]
            apart = ["\n"] if len(bullets) > 1 and self._list_at(last).parted_at(last) else []
            return self._said_at(last)[-1] + 1, [*apart, *written]
        after = label + 1
        if after < len(self._lines) and not self._lines[after].strip():
            apart = after + 1 < len(self._lines) and self._lines[after + 1].strip()
            return after + 1, [*written, *(["\n"] if apart else [])]
        return after, ["\n", *written]

    @staticmethod
    def _ended(line: str) -> str:
        return line if line.endswith("\n") else line + "\n"

    def _written(self, gone: set, put: Dict[int, List[str]]) -> str:
        """The lines with those at gone left out, and the lines of put written before the line each is put at."""
        kept: List[str] = []
        for at, line in enumerate([*map(self._ended, self._lines), ""]):
            kept.extend(put.get(at, []))
            kept.extend([] if at in gone else [line])
        return "".join(kept)

    def _read(self) -> List[IncrementLists]:
        return lists_of(self._lines)


def lists_of(lines: Sequence[str]) -> List[IncrementLists]:
    """The lists of stories each increment of lines, a thin slice's, writes, in the order the increments are written."""
    under = increment_headings(lines)
    written: List[List[int]] = []
    headed = headings_at(lines)
    for at, heading in enumerate(under):
        if at in headed:
            written.append([])
        elif heading is not None:
            written[-1].append(at)
    return [IncrementLists(strip_markup(under[at].group(2)), lines, places) for at, places in zip(headed, written)]


def _story_name(named: str) -> str:
    """The story a bullet names: its emphasized words when it says more after them, else the whole bullet."""
    emphasized = _NAMED_WITH_NOTE.match(named.strip())
    return strip_markup(emphasized.group("name")) if emphasized else strip_markup(named)


class _ThinSliceReading:
    """One read of a thin slice's lines onto a story map: the lines above its first increment, the increments read, and
    the sections a person wrote after each."""

    def __init__(self, story_map: "StoryMap", file: str) -> None:
        self.story_map = story_map
        self.file = file
        self.above: List[str] = []
        # For each increment read, the sections written after it, up to the next increment.
        self.after: List[List[str]] = []
        self.first_number = 1
        self.increments: List[MarkdownIncrement] = []
        # The map's stories by name, taken once: reading a thin slice adds increments, never stories.
        self._stories_by_name: Optional[Dict[str, "Story"]] = None

    def read(self, lines: List[str]) -> List[MarkdownIncrement]:
        headed, under, lists = headings_at(lines), increment_headings(lines), lists_of(lines)
        written: List[List[int]] = []
        for at, raw in enumerate(lines):
            if at in headed:
                self._open(raw, under[at], at + 1)
                written.append([])
            elif under[at] is not None:
                written[-1].append(at)
            elif self.increments:
                self.after[-1].append(raw)
            else:
                self.above.append(raw)
        for increment, places, held in zip(self.increments, written, lists):
            self._read_under(increment, lines, places, held)
        return self.increments

    def _open(self, raw: str, heading: "re.Match", number: int) -> None:
        """An increment, headed on this line."""
        if not self.increments:
            self.first_number = int(heading.group(1))
        name = strip_markup(heading.group(2))
        increment = MarkdownIncrement(name, len(self.increments) + 1)
        increment.source = source_at(self.file, number)
        increment.lines = IncrementLines(raw, name, self.first_number + len(self.increments))
        self.increments.append(increment)
        self.after.append([])

    def _read_under(self, increment: MarkdownIncrement, lines: List[str], places: List[int], held: IncrementLists) -> None:
        """Give increment what the lines at places, those under its heading, write: what describes it, its fields, the
        stories it delivers and those it retires, held, and keep each line as written."""
        own, end = increment.lines, len(lines)
        label = held.label if held.label is not None else end
        first = held.bullets[0][0] if held.bullets else end
        last = held.said_at(held.bullets[-1][0])[-1] if held.bullets else end
        named = dict(held.bullets)
        for at in places:
            if at < first:
                self._read_field(lines[at].strip(), increment)
                (own.described if at < label else own.above).append(lines[at])
            elif at > last:
                own.below.append(lines[at])
            elif at in named:
                self._read_bullet(lines[at], named[at], increment)
            else:
                own.bullets.append((lines[at], None, None))
        increment.retires.extend(story for _, name in held.retired if (story := self._story_named(name)) is not None)
        increment.description_text = own.description

    def _read_bullet(self, raw: str, named: str, increment: MarkdownIncrement) -> None:
        """A story bullet: the increment delivers the map's story of that name; a name the map lacks is kept as written."""
        story = self._story_named(named)
        increment.lines.bullets.append((raw, story, story.name if story is not None else ""))
        increment.stories.extend([story] if story is not None else [])

    def _story_named(self, name: str) -> Optional["Story"]:
        """The map's story called name, if the map holds one."""
        if self._stories_by_name is None:
            self._stories_by_name = self.story_map.descendants.stories_by_name()
        return self._stories_by_name.get(name)

    def _read_field(self, stripped: str, increment: MarkdownIncrement) -> None:
        """Keep the outcome, slicing notes or decision prompt the line gives increment."""
        if match := _KV_OUTCOME.match(stripped):
            increment.outcome = strip_markup(match.group(1))
        elif match := _KV_SLICING.match(stripped):
            increment.slicing_notes = strip_markup(match.group(1))
        elif match := _KV_DECISION.match(stripped):
            increment.decision_prompt = strip_markup(match.group(1))
