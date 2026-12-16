"""The parts a scenarios markdown file's reading keeps while it reads: the story section it is in, the backgrounds and
examples table being read, and the realization fence under a step; and the step a step line declares."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from harness.annotations.name import Name
from harness.graph.graph import Source

from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.stories.model.markdown.links import LINK
from cdd_guidance.practices.stories.model.markdown.markup import strip_markup, table_cells
from cdd_guidance.practices.stories.model.markdown.read_lines import HeadingLine, ReadLine
from cdd_guidance.practices.stories.model.story_map import Background, Scenario, Step, Story
from cdd_guidance.practices.stories.model.story_map_files import story_path_in


# The folder every scenarios file sits under, in the folders of the epic and sub-epic that hold its story.


@dataclass(frozen=True)
class TreeHeading:
    """The heading a scenarios file is written under (``# Sub-epic: Pay``): the name it gives the epic or sub-epic it
    heads, and its line."""

    name: str
    line: int
    file: str = ""

    @property
    def path(self) -> str:
        """The path of the epic or sub-epic the heading heads: the folders its file sits in under ``story_tests``, by
        the kebab case of its name (``story_path_in``); empty for a file outside ``story_tests``."""
        return story_path_in(self.file, self.name)


class StorySection:
    """The lines of one story in a scenarios file: its heading, background, scenarios, and text between them. The
    file links its scenarios to their story only by this section's name; once a story takes them, each scenario's story
    is its parent."""

    def __init__(self, name: str, heading: Optional[str], line: int = 0, file: str = "") -> None:
        self.name = name
        self.heading = heading
        # The scenarios file the section was read from, named as its reading names it.
        self.file = file
        # The path of the story this section holds, from the folders its file sits in under ``story_tests`` and its
        # name (``story_path_in``), worked out once: every story of the map is asked against it.
        self.path = story_path_in(file, name)
        # The line of the file the heading is on (line, where the section opens); 0 for a section with no heading.
        self.line = line if heading is not None else 0
        # The heading the whole file is written under (``# Sub-epic: Pay``), which heads the epic or sub-epic that
        # holds the section's story; none when the file has no such heading.
        self.tree_heading: Optional[TreeHeading] = None
        # The heading as read, which names the story the section becomes once that story is made.
        self.heading_line = HeadingLine(None, name, heading) if heading is not None else None
        # The section's lines as read, its heading first.
        self.lines: List[ReadLine] = [self.heading_line] if self.heading_line is not None else []
        self.background = Background("background", 1)
        self.scenarios: list = []
        # The story's own background (`### Story Background`), which the story that takes this section takes too.
        self.story_backgrounds: Optional[List[Background]] = None
        # The front matter above the file's first story heading, and the lines under this section's heading before its
        # examples, backgrounds and scenarios, which the story that takes this section keeps as written.
        self.front_matter: List[str] = []
        self.notes: List[str] = []
        self.is_taking_notes = heading is not None

    def give_notes(self, story: Story) -> None:
        """Give story the front matter and the notes this section was read with, unless it already holds some."""
        if not story.front_matter and self.front_matter:
            story.front_matter = "\n".join(self.front_matter)
        if not story.notes and self.notes:
            story.take_notes("\n".join(self.notes).strip("\n"))

    @property
    def backgrounds_written(self) -> List[Background]:
        """The backgrounds its story starts from as the section writes them: the one its scenarios share, then the one it
        heads by a name, which holds the story's examples when the shared one says nothing."""
        shared, named = self.background, list(self.story_backgrounds or [])
        if named and not shared.steps:
            for name, example in shared.examples.items():
                named[0].examples[name] = example
            return named
        return [*([shared] if shared.steps or shared.examples else []), *named]

    def names(self, story: Story, story_path: str) -> bool:
        """Whether this section holds story's scenarios: it is at story_path, the story's path as read (``path_by``),
        which the caller works out once for every section it asks, or the story was read from this section's heading,
        its own place; never its words alone."""
        read_at = story.source
        if self.path and self.path == story_path:
            return True
        return read_at is not None and (read_at.file, read_at.start_line) == (self.file, self.line)


class RealizationFence:
    """A ```realization fence under a Given, When, or Then step group, a Background's Givens among them, read as the
    call graph of the step that opens the group."""

    def __init__(self) -> None:
        self.target: Optional[Step] = None
        self.lines: List[str] = []
        self.open = False

    def accept(self, raw: str) -> bool:
        """Take the line when it opens, holds, or closes a fence; closing it gives the step its call graph."""
        stripped = raw.strip()
        if self.open:
            if stripped.startswith("```"):
                self._close()
            else:
                self.lines.append(raw.rstrip())
            return True
        if not stripped.startswith("```") or stripped[3:].strip().lower() not in ("", "realization", "call-graph"):
            return False
        self.open, self.lines = True, []
        return True

    def _close(self) -> None:
        body = "\n".join(self.lines)
        if self.target is not None and body.strip():
            self.target.call_graph = CallGraph().read(body)
        self.open, self.lines, self.target = False, [], None


class ExamplesTable:
    """The examples tables under an Examples heading: its heading level, the header row of the table being read, and
    the group heading above it; and the links to a model's headings each of those headings writes, by its words, so a
    row of the table is linked to the class its table's heading links (*heading_links*), never to one its words happen
    to name."""

    def __init__(self) -> None:
        self.open = False
        self.level = 0
        self.headers: List[str] = []
        self.group = ""
        self._group_links: List[str] = []
        self._header_links: Dict[str, List[str]] = {}

    def heading(self, kind: str, level: int, written: str) -> bool:
        """A heading of kind at level, its title as written: an Examples heading opens a table, a heading deeper than
        it names a group of its examples, and any other heading ends the table, a story's dropping its group too. True
        when the heading named a group."""
        if kind == "examples":
            self.open, self.level, self.headers, self.group, self._group_links, self._header_links = True, level, [], "", [], {}
            return False
        if kind == "heading" and self.open and level > self.level:
            self.group, self.headers, self._group_links, self._header_links = strip_markup(written), [], _links_in(written), {}
            return True
        self.open = False
        if kind == "story":
            self.group, self._group_links = "", []
        return False

    @property
    def group_links(self) -> List[str]:
        """Each link the heading of the group being read writes, whole, as written; none under no group."""
        return list(self._group_links)

    @property
    def heading_links(self) -> Dict[str, List[str]]:
        """The links of the heading that names the class the table being read is the examples of, by the heading's
        words, as written (``[cart](../../.context/domain-model.md#cart-entity)``): its group heading's, else its first
        column's header's; none when that heading writes no link. A table holds the examples of one class, so a link in
        another column's header names what that column holds and makes no row an example of it."""
        if self._group_links:
            return {self.group: self._group_links}
        first = self.headers[0] if self.headers else None
        return {first: self._header_links[first]} if first in self._header_links else {}

    def row(self, raw: str) -> Optional[dict]:
        """The example a table line gives, by header, with its group; none for a line that is no example row."""
        cells = table_cells(raw) if self.open else None
        if cells is None:
            return None
        if not self.headers:
            self._take_headers(cells)
            return None
        if all(set(cell.strip(":")) <= {"-"} for cell in cells):
            return None
        return self._fields(cells)

    def _take_headers(self, cells: List[str]) -> None:
        """The table's header row; a separator row read before any header names none."""
        if not all(re.fullmatch(r"-+|:-+:?|:?-+:?", cell) for cell in cells):
            self.headers = [strip_markup(cell) for cell in cells]
            written = {header: _links_in(cell) for header, cell in zip(self.headers, cells)}
            self._header_links = {header: links for header, links in written.items() if links}

    def _fields(self, cells: List[str]) -> dict:
        """One example row by header: its example alone when that is all it names, and its group."""
        fields = dict(zip(self.headers, (strip_markup(cell) for cell in cells)))
        if set(fields) <= {"example", "group"} and fields.get("example"):
            fields = {"example": fields["example"]}
        if self.group:
            fields.setdefault("group", self.group)
        return fields

    def label(self, fields: Dict[str, str], index: int, shared: bool) -> str:
        """The name an example row is kept under: its example or name column, else, for an example the story's
        scenarios share, its first column or its group, and for a scenario's own row, such as a row of a Scenario
        Outline, its scenario column; else its place."""
        first = str(fields.get(self.headers[0], "")).strip("+ ") if shared and self.headers else ""
        own = "" if shared else fields.get("scenario")
        return str(fields.get("example") or fields.get("name") or first or (self.group if shared else "") or own or f"example-{index}")


def _links_in(written: str) -> List[str]:
    """Each markdown link written text holds, whole, in the order it writes them."""
    return [found.group(0) for found in LINK.finditer(written)]


class BackgroundReading:
    """The backgrounds a scenarios file's lines declare for the story being read: the story's own (`Story
    Background`), the one its scenarios share (a Background above them), and a scenario's own (a Background under its
    heading); and which of them the lines being read belong to."""

    def __init__(self) -> None:
        self.shared = Background("background", 1)
        self.local: Optional[Background] = None
        self.story: Optional[Background] = None
        self.took_step = False
        self.open = False
        self.story_open = False

    def restart(self, shared: Background) -> None:
        """A new story section: its shared background, and none of the story before it."""
        self.shared, self.local, self.story = shared, None, None
        self.took_step = self.open = self.story_open = False

    def heading(self, kind: str, name: str, in_scenario: bool, read_at: Source) -> None:
        """A heading of kind, read at read_at: a Story Background (called name) opens the story's own; a Background
        opens a scenario's own under its heading, else the one its story's scenarios share; a scenario heading ends
        both; any other heading ends the background being read, while the story's own stays open. A background names
        the line of the heading that opens it as where it was read, so it is found there and not on its first step."""
        if kind == "story-background":
            self.story, self.story_open, self.open = Background(name, 1), True, False
            self.story.source = read_at
        elif kind == "background":
            self.open, self.took_step = True, False
            self.local = Background("background", 1) if in_scenario else self.local
            (self.local if in_scenario else self.shared).source = read_at
        else:
            self.open = False
            self.story_open = self.story_open and kind != "scenario"

    def blank_line(self) -> None:
        """A blank line ends a scenario's own background, whose steps follow it; a story's goes on to its next heading,
        its givens parted by blank lines, tables or blocks."""
        if self.open and self.took_step and self.local is not None:
            self.open = False

    def owner_of(self, keyword: str) -> Optional[Background]:
        """The background a step line with keyword belongs to; none when it belongs to the scenario. A When or Then
        line ends a background."""
        if self.story_open:
            if self.story is None:
                self.story = Background("background", 1)
            return self.story
        if self.open and keyword.lower() in ("when", "then"):
            self.open = False
        if not self.open:
            return None
        self.took_step = True
        return self.local if self.local is not None else self.shared

    def example_owner(self) -> Background:
        """The background an example row outside any scenario belongs to: the story's own while it is being read."""
        return self.story if self.story_open and self.story is not None else self.shared

    def give(self, scenario: Scenario, section: StorySection) -> None:
        """The scenario's backgrounds (a copy of the shared one, then its own), and the story's own to its section."""
        backgrounds = self._scenario_backgrounds()
        if backgrounds:
            scenario.backgrounds = backgrounds
        if self.story is not None and self.story.steps and section.story_backgrounds is None:
            section.story_backgrounds = [self.story]
        self.local = None

    def _scenario_backgrounds(self) -> List[Background]:
        """What the scenario starts from: a copy of the shared background, then the scenario's own, which its story test
        runs after it. The shared one holds its story's examples, whether or not it has steps."""
        shared = [self._shared_copy()] if self.shared.steps or self.shared.examples else []
        own = [self.local] if self.local is not None and (self.local.steps or self.local.examples) else []
        return [*shared, *own]

    def _shared_copy(self) -> Background:
        """A copy of the shared background for one scenario, read where the shared one was."""
        copy = self.shared.clone()
        copy.source = self.shared.source
        return copy
