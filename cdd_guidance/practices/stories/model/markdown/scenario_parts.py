"""The parts a scenarios markdown file's reading keeps while it reads: the story section it is in, the backgrounds and
examples table being read, and the realization fence under a step; and the step a step line declares."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Dict, List, Optional

from harness.annotations.name import Name
from harness.graph.graph import Source

from cdd_guidance.practices.source_code import CallGraph
from cdd_guidance.practices.stories.model.markdown.links import LINK
from cdd_guidance.practices.stories.model.markdown.markup import TABLE_LINE, strip_markup
from cdd_guidance.practices.stories.model.markdown.read_lines import HeadingLine, ReadLine
from cdd_guidance.practices.stories.model.story_map import Background, Scenario, Step, Story


# The folder every scenarios file sits under, in the folders of the epic and sub-epic that hold its story.
_STORY_TESTS = "story_tests"


@dataclass(frozen=True)
class TreeHeading:
    """The heading a scenarios file is written under (``# Sub-epic: Pay <!-- id:ep-p4y001 -->``): the name it gives
    the epic or sub-epic it heads, its line, and the identity its mark names, empty when it carries none."""

    name: str
    line: int
    identity: str = ""


class StorySection:
    """The lines of one story in a scenarios file: its heading, background, scenarios, and text between them. The
    file links its scenarios to their story only by this section's name; once a story takes them, each scenario's story
    is its parent."""

    def __init__(self, name: str, heading: Optional[str], line: int = 0, file: str = "") -> None:
        self.name = name
        self.heading = heading
        # The scenarios file the section was read from, named as its reading names it.
        self.file = file
        # The line of the file the heading is on (line, where the section opens); 0 for a section with no heading.
        self.line = line if heading is not None else 0
        # The identity the heading's mark names (``<!-- id:st-4k2p9x -->``), which a story the map does not hold takes;
        # empty for a heading with none, or a section with no heading.
        self.identity = ""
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

    def names(self, story: Story) -> bool:
        """Whether this section holds story's scenarios: it is at the story's path (``path``), or the story was read from
        this section's heading, its own place; never its words alone."""
        read_at = story.source
        if self.path and self.path == story.path_by(None):
            return True
        return read_at is not None and (read_at.file, read_at.start_line) == (self.file, self.line)

    @property
    def path(self) -> str:
        """The path of the story this section holds (``story_path_in``)."""
        return story_path_in(self.file, self.name)


def story_path_in(file: str, name: str) -> str:
    """The path of the story called name in the scenarios file file: the folders file sits in under ``story_tests``,
    the epic and sub-epic that hold the story, then the kebab case of name; empty for a file outside ``story_tests``,
    whose folders name no epic. A last folder named as the story is the story's own folder, as the acceptance tests
    fidelity declares it (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.md``), and no epic."""
    folders = PurePosixPath(file.replace("\\", "/")).parent.parts
    if _STORY_TESTS not in folders:
        return ""
    under = list(folders[len(folders) - folders[::-1].index(_STORY_TESTS):])
    own = Name(name.strip()).kebab
    if under and under[-1] == own:
        under.pop()
    return "/".join([*under, own])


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
    row of the table is linked to the class a heading's own link names, never to one its words happen to name."""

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
    def heading_links(self) -> Dict[str, List[str]]:
        """The links the group heading and the header row of the table being read write, by the heading's words, as
        written (``[cart](../../.context/domain-model.md#cart-entity)``); only the headings that write one."""
        found = {self.group: self._group_links} if self._group_links else {}
        found.update(self._header_links)
        return found

    def row(self, raw: str) -> Optional[dict]:
        """The example a table line gives, by header, with its group; none for a line that is no example row."""
        table_line = TABLE_LINE.match(raw) if self.open else None
        if table_line is None:
            return None
        cells = [cell.strip() for cell in table_line.group(1).split("|")]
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
        if self.open and self.took_step:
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
        """The scenario's background (its own, else a copy of the shared one), and the story's own to its section."""
        backgrounds = self._scenario_backgrounds()
        if backgrounds:
            scenario.backgrounds = backgrounds
        if self.story is not None and self.story.steps and section.story_backgrounds is None:
            section.story_backgrounds = [self.story]
        self.local = None

    def _scenario_backgrounds(self) -> List[Background]:
        """The scenario's own background, taking the shared examples when it has none; else a copy of the shared one
        when it holds anything; else none."""
        local = self.local
        if local is not None and (local.steps or local.examples):
            if not local.examples and self.shared.examples:
                local.examples = self.shared.examples.clone(local)
            return [local]
        return [self._shared_copy()] if self.shared.steps or self.shared.examples else []

    def _shared_copy(self) -> Background:
        """A copy of the shared background for one scenario, read where the shared one was."""
        copy = self.shared.clone()
        copy.source = self.shared.source
        return copy
