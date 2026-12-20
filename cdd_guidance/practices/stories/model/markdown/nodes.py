"""Markdown format story nodes - all seven StoryNode subtypes plus I/O.

Layout produced:

    # Epic 1
    ## Epic 1
    - Story 1
    - Story 2
    ## Epic 2
    # Epic 2

A map's text is read by the reading made for its notation (``map_reading``), and a scenarios file by its own
(``scenario_file``); the nodes here keep only what they were read as.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from harness.graph.file_lines import long_path, text_at
from harness.graph.location import Location
from harness.graph.node_lines import NodeLines
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.guidance.link_target import LinkTarget
from harness.markdown.front_matter import FrontMatter

from cdd_guidance.practices.sketch_document.discovery_document import DiscoveryDocument
from cdd_guidance.practices.stories.model.story_map import NOT_ON_STORY_MAP, Epic, Story, StoryType, actors_in
from cdd_guidance.practices.stories.model.story_map import Background, Examples, Step, StepType, Scenario
from cdd_guidance.practices.stories.model.estimate_line import estimate_line
from cdd_guidance.practices.stories.model.story_notes import DescribedNotes
from cdd_guidance.practices.stories.model.story_map_files import SCENARIOS_ARTIFACT, STORY_FILE_SUFFIXES, StoryMapFiles, is_story_map_file, path_from, source_at
from cdd_guidance.practices.stories.model.markdown.links import LINK, StoryMapLinks, linked_as_read, linked_at_name, links_to_gone_taken_off, unlink
from cdd_guidance.practices.stories.model.markdown.map_reading import described, described_under, has_map_structure, is_outline, outline_level, OutlineLines, read_at, read_map, read_node, ReplacedOutline
from cdd_guidance.practices.stories.model.markdown.outline_node_lines import heading_lines
from cdd_guidance.practices.stories.model.markdown.markup import STEP_LINE, ExampleRowLine, MarkdownExample, MarkdownStep, step_block_lines, step_line, step_lines, strip_backticks, strip_markup, table_line
from cdd_guidance.practices.stories.model.markdown.scenario_file import SCENARIO_HEADING, ScenarioFileReading, ScenarioFiles, heading_of
from cdd_guidance.practices.stories.model.markdown.scenario_node_lines import ScenarioNodeLines
from cdd_guidance.practices.stories.model.markdown.read_lines import ExampleLine, HeadingLine, HeldLines, KeptLine, ReadLine, ReadScenarioDocument, written_lines
from cdd_guidance.practices.stories.model.markdown.scenario_parts import StorySection
from cdd_guidance.practices.stories.model.story_map import StoryMap
from cdd_guidance.practices.stories.model.markdown.thin_slice import MarkdownIncrement, ThinSlice
from harness.guidance.practice_formats import OnFile, Written

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts
    from cdd_guidance.practices.stories.model.story_map import StoryNode

# The heading a sketch writes its Stories section under, which tells a sketch from a story map already written.
_SKETCH_SECTION = "## stories:"
# Markdown has six heading levels; an outline nested deeper writes its headings at the sixth.
_DEEPEST_HEADING = 6
# The heading level a story's scenarios section writes its backgrounds, scenarios and Examples at, and a heading at or
# below it.
_SECTION_TOP = 3
_SECTION_HEADING = re.compile(r"^(#{3,6}) (.*)$")
# The edit that only leads a story's heading on a story map to the file it heads, as a story's first scenarios file
# written, moved or taken away leaves it to be led (card decd803e8553).
LINKED_TO_ITS_FILE = "linked_to_its_file"
# The edits that write an epic's or a story's heading on a story map, which lead it to the file it heads.
_HEADING_EDITS = ("rename", "change_actor", "change_kind", LINKED_TO_ITS_FILE)
# A term a step names underlined and not yet linked, ``++Cart++``, which its story's term target links.
_UNDERLINED_TERM = re.compile(r"\+\+([^\[\]+\n]+?)\+\+")


# The heading level the scenarios template writes a scenario and an outline's Examples at, under Behaviors.
_TEMPLATE_SCENARIO_MARKS = "####"
# The name a story's background has when the file heads it only `### Background`.
_SHARED_BACKGROUND = "background"


# How a story's own scenarios file ends, after the story's name in snake case.
_SCENARIOS_FILE_SUFFIX = STORY_FILE_SUFFIXES[0]


class MarkdownScenario(Scenario):
    """Scenario leaf node for the Markdown format; a scenarios file is read into these by ScenarioFileReading. An edit
    renders it through the markdown adapter (*PersistentNode* ``_span_rendered``): its span is its heading, its
    description, its steps and its examples (*ScenarioNodeLines*), read as a scenarios file reads them and written as
    it writes them (``document_text``)."""

    example_class = MarkdownExample

    def __init__(self, name: str = "", sequential_order: int = 0) -> None:
        super().__init__(name, sequential_order)
        # The lines the scenario was read with, its heading first, so an unchanged scenario is written back as read;
        # None for a scenario not read from a scenarios document.
        self.read_lines: Optional[List[ReadLine]] = None
        # The description its lines were read with, between its heading and its first step.
        self.read_description = ""

    def take_description(self) -> None:
        """Take as its description the lines read between its heading and its first step, and keep it as read."""
        self.read_description = "".join(line.text for line in self._description_lines()).strip()
        self.description_text = self.read_description

    def _description_lines(self) -> List[KeptLine]:
        """The lines read just under its heading, up to its first step, example or heading."""
        under = []
        for line in (self.read_lines or [])[1:]:
            if not isinstance(line, KeptLine) or line.text.lstrip().startswith("#"):
                break
            under.append(line)
        return under

    def heading(self, marks: str) -> str:
        """`### Scenario: name`, or `### Scenario Outline: name` for an outline, at the heading level marks gives."""
        kind = "Scenario Outline" if self.is_outline else "Scenario"
        return f"{marks} {kind}: {self.name}"

    def lines(self) -> List[str]:
        """This scenario as markdown: its heading, its own backgrounds, its steps in Given, When, Then order, and its
        examples table."""
        lines = [self.heading("###"), ""]
        for background in self.backgrounds:
            if background.steps:
                lines.extend(["### Background", ""])
                lines.extend(line for step in background.steps for line in step_lines(step))
                lines.append("")
        lines.extend(line for step in self.steps_in(StepType.GIVEN) for line in step_lines(step))
        for when_steps, then_steps in self.when_then_runs():
            lines.extend(line for step in [*when_steps, *then_steps] for line in step_lines(step))
        if self.examples:
            lines.append("")
        lines.extend(example_table_lines(self.examples))
        return lines if lines[-1] == "" else lines + [""]

    def template_lines(self) -> List[str]:
        """This scenario as the scenarios template writes it under its story's Behaviors heading: its heading, its
        steps in Given, When, Then order, then an outline's examples table under its own Examples heading."""
        steps = [*self.steps_in(StepType.GIVEN), *(step for whens, thens in self.when_then_runs() for step in [*whens, *thens])]
        lines = [self.heading(_TEMPLATE_SCENARIO_MARKS), "", *step_block_lines(steps)]
        if self.examples:
            lines.extend(["", *example_table_lines(self.examples, _TEMPLATE_SCENARIO_MARKS)])
        if self.note:
            steps_end = 2 + len(step_block_lines(steps))
            lines[steps_end:steps_end] = ["", *(f"> {line}".rstrip() for line in self.note.splitlines())]
        return lines if lines[-1] == "" else lines + [""]

    def document_text(self) -> str:
        """This scenario in a scenarios document: each line as it was read, with its heading and steps written anew
        where the model changed them; a scenario not read from a document is written whole, as ``lines`` writes it."""
        if self.read_lines is None:
            return "\n".join(self.lines())
        return written_lines(self._lines_described())

    def _lines_described(self) -> List[ReadLine]:
        """The lines it was read with, its description written between its heading and its first step as it is now,
        after a blank line, when it changed: a blank line before a step below it, none at its end."""
        if self.description_text.strip() == self.read_description:
            return self.read_lines
        heading, under = self.read_lines[0], self._description_lines()
        ending = heading.text[len(heading.text.rstrip("\r\n")):] or "\n"
        written = described_under(self.description_text, [line.text.rstrip("\r\n") for line in under])
        return [heading, *(KeptLine(line + ending) for line in written), *self.read_lines[1 + len(under):]]

    def heading_written(self, read: HeadingLine) -> str:
        """Its heading as read while it says the same name and kind, else written anew at the level read, with the link
        the heading read carried around its name (``linked_as_read``)."""
        if read.said == (self.name, self.is_outline):
            return read.text
        return linked_as_read(read.text, f"{self.heading(read.text.split(' ', 1)[0])}\n")

    def span_lines(self, texts: FileTexts, place: Optional[Location]) -> ScenarioNodeLines:
        """Its heading and every line of it in its scenarios file, at place, else where it is read from."""
        return ScenarioNodeLines(self._graph_node, texts, place)

    def span_read(self, lines: List[str], adapter: type) -> Optional["MarkdownScenario"]:
        """The scenario its span, lines, writes, read as a scenarios file reads it; none when they write none."""
        sections = ScenarioFileReading("\n".join(lines) + "\n", "", type(self)).read()
        return next((scenario for section in sections for scenario in section.scenarios), None)

    def span_render(self, read: "MarkdownScenario") -> List[str]:
        """read as a scenarios file writes it: each line as read, what the edit changed written anew."""
        return read.document_text().splitlines()

    def span_edited(self, read: "MarkdownScenario", operation: str, arguments: Dict[str, Any]) -> None:
        """Make operation's edit on read: its name, its description, or what its at-th step says, counting each And
        and But."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "edit_description":
            read.description_text = arguments["description"].strip()
        elif operation == "step_said":
            self._step_held(read, arguments["at"], operation).say(arguments["keyword"], arguments["text"])
        elif operation == "continued":
            _continued(self._step_held(read, arguments["at"] - 1, operation), arguments["keyword"], arguments["text"])
        elif operation == "made_outline":
            read.is_outline = True
        elif operation == "example_added":
            read.example_put(arguments["name"], arguments["cells"])
        else:
            raise OwnLinesNotWritten(self, operation)

    def _step_held(self, read: "MarkdownScenario", at: int, operation: str) -> "Step":
        """The at-th step its lines hold, counting each And and But; refused (*OwnLinesNotWritten*) when they hold
        fewer, as when the model the edit was made on holds steps the file does not, so the format fails that write
        alone and every other write goes on."""
        steps = _steps_flat(read)
        if not 0 <= at < len(steps):
            raise OwnLinesNotWritten(self, operation)
        return steps[at]

    def example_put(self, name: str, cells: Dict[str, str]) -> None:
        """Put in a row named name, saying cells, after the last row of its Examples table, under the table's columns;
        for its first row, the table, its columns those cells names, under an Examples heading one level below its own
        heading, after its last line that is not blank."""
        lines = self.read_lines or []
        rows = [at for at, line in enumerate(lines) if isinstance(line, ExampleLine)]
        if rows:
            last = lines[rows[-1]].example
            read = ExampleRowLine(last.read.written(cells, {}), last.read.headers, last.read.links)
            put, at = [], rows[-1] + 1
        else:
            ending = _ending_of(lines[0].text) if lines else "\n"
            headers = list(cells)
            read = ExampleRowLine(f"{table_line(cells[header] for header in headers)}{ending}", headers)
            marks = lines[0].text.split(" ", 1)[0] + "#" if lines else _TEMPLATE_SCENARIO_MARKS
            put = [KeptLine(ending), KeptLine(f"{marks} Examples{ending}"), KeptLine(ending), KeptLine(f"{table_line(headers)}{ending}"), KeptLine(f"{table_line('---' for _ in headers)}{ending}")]
            at = next((place + 1 for place in range(len(lines) - 1, -1, -1) if not (isinstance(lines[place], KeptLine) and not lines[place].text.strip())), len(lines))
        example = MarkdownExample(name, dict(cells), read)
        example.sequential_order = len(self.examples) + 1
        self.examples[name] = example
        lines[at:at] = [*put, ExampleLine(example)]


def _ending_of(text: str) -> str:
    """The line ending text was read with; a newline for a line read with none."""
    return text[len(text.rstrip("\r\n")):] or "\n"


def _steps_flat(scenario: "MarkdownScenario") -> List["Step"]:
    """Each step of scenario and each And and But chained onto it, in the order its lines write them."""
    return [each for first in scenario.steps for each in (first, *first.ands)]


def _continued(above: "Step", keyword: str, text: str) -> None:
    """Chain a step saying text, opening with keyword, onto the chain above is in, just after above."""
    top = above.parent if isinstance(above.parent, Step) else above
    chained = top.ands
    at = 0 if above is top else chained.index(above) + 1
    continued = type(above)(text, top.step_type)
    continued.keyword = keyword
    for order, step in enumerate([*chained[:at], continued, *chained[at:]], start=1):
        step.sequential_order = order
    top.ands = [*chained[:at], continued, *chained[at:]]


def _example_tables(examples: "Examples") -> List[tuple]:
    """The examples as tables, in the order each first appears: (group, headers, each example's cells),
    one per group and set of columns, each row's cells as its table writes them (``Example.table_cells``); its group is
    the heading above its table, not a column."""
    tables: Dict[tuple, tuple] = {}
    for example in examples.values():
        cells = example.table_cells
        group = str(cells.pop("group", None) or "")
        tables.setdefault((group, tuple(cells.keys())), (group, tuple(cells.keys()), []))[2].append(cells)
    return list(tables.values())


def example_table_lines(examples: "Examples", marks: str = "###") -> List[str]:
    """Examples as markdown tables under an Examples heading at the level marks gives: one table per group and set of
    columns; a step links an example by its path."""
    if not examples:
        return []
    lines = [f"{marks} Examples", ""]
    for group, headers, entries in _example_tables(examples):
        if group:
            lines.extend([f"#### {group}", ""])
        lines.append(table_line(headers))
        lines.append(table_line("---" for _ in headers))
        lines.extend(table_line(cells.get(header, "") for header in headers) for cells in entries)
        lines.append("")
    return lines


# -- Leaf node types -----------------------------------------------------------

class OutlinedNode:
    """*OutlinedNode* is how an epic or story writes its own lines when an edit renders it through the markdown adapter
    (*PersistentNode* ``_span_rendered``). On an outline story map its span is its heading and the lines under it up to
    the next heading (*OutlineNodeLines*), read as the outline's reading reads it at its level and rendered as the
    outline writes it. In a scenarios file its span is the heading that names it there, a ``Story:`` or ``Sub-epic:``
    heading, and the lines under it up to the next heading, read as that file's reading reads the heading and
    rendered as it writes it (``heading_written``), its description under it. The edit is made on what was read: a
    rename, a description, or the actor a story points from."""

    # The heading level its span was read at, which its render writes it at; none until it is read from a span.
    span_level = 0
    # The heading a scenarios file names it under, as read from its span; none for a node read from a story map.
    span_heading: Optional[HeadingLine] = None
    # The lines under that heading as read, up to the next heading.
    span_under: List[str] = []

    def span_lines(self, texts: FileTexts, place: Optional[Location]) -> NodeLines:
        """Its heading and the lines under it, at place, else where it is read from (``heading_lines``)."""
        return heading_lines(self._graph_node, texts, place)

    def span_read(self, lines: List[str], adapter: type) -> Optional["StoryNode"]:
        """The epic or story its span, lines, writes: read as the outline's reading reads it at its heading's level,
        else as a scenarios file reads the heading that names it, with the lines under it as its description; none when
        the first line heads neither."""
        if not lines:
            return None
        if is_outline(lines[:1]):
            read = read_node(adapter(), lines)
            if read is not None:
                read.span_level = outline_level(lines[0])
            return read
        kind, found = heading_of(lines[0])
        if kind not in ("story", "tree"):
            return None
        read = type(self).named(strip_markup(found.group(found.lastindex)))
        read.span_heading = HeadingLine(read, read.name if kind == "story" else (found.group(1), read.name), lines[0])
        read.span_under = lines[1:]
        read.description_text = "\n".join(read.span_under).strip()
        return read

    def span_render(self, read: "StoryNode") -> List[str]:
        """read as the outline writes it at the level it was read: its heading and the lines under it; or its heading
        as a scenarios file writes it, its description under it."""
        if read.span_heading is None:
            return read.outline_lines(read.span_level, None)
        return [read.heading_written(read.span_heading).rstrip("\r\n"), *described_under(read.description_text, read.span_under)]

    def span_edited(self, read: "StoryNode", operation: str, arguments: Dict[str, str]) -> None:
        """Make operation's edit on read: its name, its description, the actor a story points from, none when the
        actor is empty, or a story's kind, which its heading's mark names. An edit of its heading on a story map leads
        the heading to the file it heads first (``_heading_linked``), which is all ``LINKED_TO_ITS_FILE`` does."""
        if operation in _HEADING_EDITS and read.span_heading is None and read.outline is not None:
            read.outline.heading = self._heading_linked(read, read.outline.heading)
        if operation == LINKED_TO_ITS_FILE:
            return
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "edit_description":
            read.description_text = self._described(read, arguments["description"])
        elif operation == "change_actor":
            read.actors = actors_in(arguments["actor"])
        elif operation == "change_kind" and isinstance(read, Story):
            read.story_type = StoryType(arguments["kind"])
        else:
            raise OwnLinesNotWritten(self, operation)

    def _heading_linked(self, read: "StoryNode", heading: str) -> str:
        """heading, read's heading on a story map, with each link to a file that is gone taken off, and a story that
        links to no file linked to the scenarios file the graph holds for it, as a render of the whole map links it
        (*StoryMapLinks* ``story_file``): a link nobody kept right sent the reader to no page, and a story whose link was
        lost in a move of the map's headings stayed unlinked, with no tool to set it right (card c5873405647e)."""
        node = self._graph_node
        folder = (Path(node.practice.reading.in_graph.source_root) / self.change_file).parent
        heading = links_to_gone_taken_off(heading, folder)
        if not isinstance(read, Story) or LINK.search(heading):
            return heading
        return linked_at_name(heading, strip_backticks(read.name), StoryMapLinks(folder).written(self._scenarios_file()))

    def _scenarios_file(self) -> Optional[LinkTarget]:
        """The file the graph holds this story's scenarios in, at the heading that names it when the file holds other
        stories, else its story test in code; none when no file but the map writes it."""
        # The graph's links read the markdown scenarios files, whose package imports this module.
        from cdd_guidance.practices.stories.model.graph_story_links import GraphStoryLinks

        node = self._graph_node
        tree = node.practice.reading.story_tree
        links = tree.story_links or GraphStoryLinks(tree)
        return links.of(node, tree.tests_and_scenarios_files(node)[0]).file

    def _described(self, read: "StoryNode", description: str) -> str:
        """What read says under its heading once description is written in: in a scenarios file, the notes with the
        description in place of what they say before their first heading, every section headed below it kept
        (*DescribedNotes*); on a story map, description alone."""
        if read.span_heading is None:
            return description.strip()
        return DescribedNotes("\n".join(read.span_under)).described(description)


class MarkdownStory(OutlinedNode, Story):
    scenario_class = MarkdownScenario

    def __init__(self, name: str, sequential_order: int = 0, story_type: StoryType = StoryType.USER) -> None:
        super().__init__(name, sequential_order, story_type)
        # The lines the story was read with in a scenarios document, its heading first when it has one, so an
        # unchanged story is written back as read; None for a story read from anywhere else.
        self.read_lines: Optional[List[ReadLine]] = None
        # The lines it was read with in an outline story map; None for a story read from anywhere else.
        self.outline: Optional[OutlineLines] = None

    def document_text(self) -> str:
        """This story in a scenarios document: each line as it was read, with its heading, steps, and scenarios
        written anew where the model changed them; a story not read from a document is written as its heading, then its
        section as its own scenarios file writes it."""
        if self.read_lines is None:
            return "\n".join([self._story_heading("#"), "", *self._scenario_section_lines()]).rstrip() + "\n"
        held = [line.node for line in self.read_lines if isinstance(line, HeldLines)]
        out = [written_lines(self.read_lines, self.scenarios)]
        out.extend(self._as_markdown(scenario).document_text() for scenario in self.scenarios if not any(scenario is node for node in held))
        return "".join(out)

    def heading_written(self, read: HeadingLine) -> str:
        """Its heading as read while it says the same name, else written anew at the level read, with the link the
        heading read carried around its name (``linked_as_read``)."""
        return read.text if read.said == self.name else linked_as_read(read.text, f"{self._story_heading(read.text.split(' ', 1)[0])}\n")

    def _story_heading(self, marks: str) -> str:
        """`# Story: name` at the heading level marks gives."""
        return f"{marks} Story: {self.name}"

    def _as_markdown(self, scenario: Scenario) -> MarkdownScenario:
        """The scenario as markdown writes it: itself when it is one, else a markdown copy of it."""
        return scenario if isinstance(scenario, MarkdownScenario) else MarkdownScenario.copy_of(scenario)

    def scenarios_text(self) -> str:
        """This story's own scenarios file: its front matter, its heading and the notes under it, the examples its
        scenarios share, its backgrounds, then its scenarios, each domain term a step names linked as the notes link
        it."""
        lines = [self.front_matter, ""] if self.front_matter else []
        lines.extend([self._story_heading("##"), ""] if self.name else [])
        lines.extend([self.notes, ""] if self.notes else [])
        lines.extend(self._terms_linked(line) if STEP_LINE.match(line) else line for line in self._template_lines())
        return "\n".join(lines).rstrip() + "\n"

    def _terms_linked(self, line: str) -> str:
        """A step line with each underlined term the story's term targets name written as its link, ``++Cart++`` as
        ``++[Cart](domain-model.md#cart-entity)++``; every other term as it is."""
        def linked(match: re.Match) -> str:
            target = self.term_targets.get(match.group(1).strip())
            return f"++[{match.group(1)}]({target})++" if target else match.group(0)
        return _UNDERLINED_TERM.sub(linked, line)

    def _template_lines(self) -> List[str]:
        """The story's examples, its background and its scenarios under the headings the scenarios template writes:
        Examples, Background, then Behaviors with each scenario under it."""
        story_examples = self.backgrounds[0].examples if self.backgrounds and self.backgrounds[0].examples else self._shared_examples()
        lines = example_table_lines(story_examples)
        for background in (background for background in self.backgrounds if background.steps):
            heading = "### Background" if background.name == _SHARED_BACKGROUND else f"### Story Background: {background.name}"
            lines.extend([heading, "", *step_block_lines(background.steps), ""])
        if self.scenarios:
            lines.extend(["### Behaviors", ""])
        for scenario in self.scenarios:
            lines.extend(self._as_markdown(scenario).template_lines())
        return lines

    def outline_lines(self, level: int, links: Optional[StoryMapLinks]) -> List[str]:
        """This story as an outline heading at level, linked to its own file when links name one, with its
        backgrounds and scenarios one heading level below."""
        actor = f"{strip_backticks(self.actor)} " if self.actors else ""
        heading = f"{'#' * min(level, _DEEPEST_HEADING)} {self.story_type.outline_mark} {actor}--> {self.label(links)}"
        lines = _outlined(self, heading)
        if not self.scenarios and not self.backgrounds:
            return lines
        section = "\n".join(self._scenario_section_lines()).rstrip()
        return lines + [""] + [self._nested_under(level, line) for line in section.splitlines()]

    def _nested_under(self, level: int, line: str) -> str:
        """A line of this story's scenarios section under its outline heading at level: a heading of the section moves
        down with it, a group of examples staying below its Examples heading; any other line stays as it is."""
        heading = _SECTION_HEADING.match(line)
        if heading is None:
            return line
        marks = len(heading.group(1)) + level + 1 - _SECTION_TOP
        return f"{'#' * min(marks, _DEEPEST_HEADING)} {heading.group(2)}"

    def label(self, links: Optional[StoryMapLinks]) -> str:
        """The story's name, linked to its own file when links name one."""
        name = strip_backticks(self.name)
        target = links.story_file(self) if links is not None else ""
        return f"[{name}]({target})" if target else name

    def _scenario_section_lines(self) -> List[str]:
        lines = example_table_lines(self._shared_examples())
        for background in self.backgrounds:
            if not background.steps:
                continue
            lines.extend([f"### Story Background: {background.name}", ""])
            lines.extend(line for step in background.steps for line in step_lines(step))
            lines.append("")
            # The story background's own examples sit in its section, so they read back onto the story.
            lines.extend(example_table_lines(background.examples))
        for scenario in self.scenarios:
            lines.extend(scenario.lines())
        return lines

    def _shared_examples(self):
        """The examples the first of this story's scenarios with a background that holds any shares."""
        return next((background.examples for scenario in self.scenarios for background in scenario.backgrounds if background.examples), {})

    def load_scenarios(self, sections: List[StorySection]) -> None:
        """Take a copy of each scenario of the sections that write this story (``StorySection.names``), once each, with
        the story's own background and the examples the first scenario's background shares, and keep the heading of
        each section read anywhere but where this story was."""
        took_examples = False
        seen = set()
        path = self.path_by(None)
        for section in (section for section in sections if section.names(self, path)):
            if (section.file, section.line) != (self.source.file, self.source.start_line):
                self.headings.add(section.file, section.line)
            section.give_notes(self)
            self._take_story_backgrounds(section.story_backgrounds)
            for scenario in section.scenarios:
                scenario = scenario.clone()
                key = self._scenario_key(scenario)
                if key in seen:
                    continue
                seen.add(key)
                self.scenarios.append(scenario)
                if not took_examples:
                    took_examples = self._take_background_examples(scenario)

    def _scenario_key(self, scenario: Scenario) -> tuple:
        """What makes a scenario read twice the same one: its name and every step's keyword and text."""
        steps = tuple((step.keyword, step.text, tuple((extra.keyword, extra.text) for extra in step.ands)) for step in scenario.steps)
        return (scenario.name, steps)

    def _take_story_backgrounds(self, carried: Optional[List[Background]]) -> None:
        """The story's own background a section read, unless this story already has background steps."""
        if not carried or any(background.steps for background in self.backgrounds):
            return
        if not self.backgrounds:
            self.backgrounds = list(carried)
        else:
            named, held = carried[0], self.backgrounds[0]
            held.name, held.source, held.steps = named.name, named.source, list(named.steps)

    def _take_background_examples(self, scenario: Scenario) -> bool:
        took = False
        for background in scenario.backgrounds:
            if not background.examples:
                continue
            if not self.backgrounds:
                self.backgrounds.append(Background("background", 1))
            for example_name, example in background.examples.items():
                self.backgrounds[0].examples[example_name] = example
            took = True
        return took


def _outlined(node: "StoryNode", heading: Optional[str]) -> List[str]:
    """node's heading line and the lines under it, holding its description: as it was read in an outline where nothing
    changed them; heading is none for the story map, whose lines above its first epic have none."""
    if node.outline is not None:
        return node.outline.written(node, heading)
    return [*([heading] if heading is not None else []), *described(node.description_text)]


class MarkdownEpic(OutlinedNode, Epic):
    story_class = MarkdownStory

    def __init__(self, name: str, sequential_order: int = 0) -> None:
        super().__init__(name, sequential_order)
        # The lines it was read with in an outline story map; None for an epic read from anywhere else.
        self.outline: Optional[OutlineLines] = None

    def heading_written(self, read: HeadingLine) -> str:
        """The heading of the scenarios document that names this epic, as read while it names it, else anew, with the
        link the heading read carried around its name (``linked_as_read``)."""
        level, name = read.said
        return read.text if name == self.name else linked_as_read(read.text, f"# {level}: {self.name}\n")

    def outline_lines(self, level: int, links: Optional[StoryMapLinks]) -> List[str]:
        """This epic as outline headings at level, every heading at column 0 so it has an anchor to link to: its
        description, its estimate (after its stories for a sub-epic) unless its lines as read hold it where the person
        wrote it, its stories, then its sub-epics one level deeper."""
        lines = _outlined(self, f"{'#' * min(level, _DEEPEST_HEADING)} (E) {strip_backticks(self.name)}")
        held = self.outline is not None and self.outline.estimate_at is not None
        estimate = [estimate_line(self.estimate)] if self.estimate and not held else []
        stories = [line for story in self.stories_on_the_map for line in story.outline_lines(level + 1, links)]
        lines.extend([*estimate, *stories] if level == 1 else [*stories, *estimate])
        lines.extend(line for child in self.epics for line in child.outline_lines(level + 1, links))
        return lines

    def heading_lines(self, depth: int, links: Optional[StoryMapLinks]) -> List[str]:
        """This epic as a heading at depth, its nested epics below it, then its stories as bullets with their
        scenarios beneath. A top epic's own stories have no place in headings."""
        lines = [f"{'#' * depth} {self.name}"]
        lines.extend(line for nested in self.epics for line in nested.heading_lines(depth + 1, links))
        if depth == 1:
            return lines
        for story in self.stories_on_the_map:
            lines.append(f"- {story.label(links)}")
            lines.extend(f"  - {scenario.name}" for scenario in story.scenarios)
        return lines


# -- Root node + I/O -----------------------------------------------------------


class MarkdownParseError(Exception):
    """Raised when a document is not a valid Markdown story map."""


class MarkdownStoryMap(StoryMap):
    """Markdown story-map I/O. render writes a story map as story-map.md text; parse reads that text into a new map,
    each node naming the line it was read on when the text came from a file."""

    suffixes = (".md",)
    epic_class = MarkdownEpic
    increment_class = MarkdownIncrement

    def __init__(self) -> None:
        super().__init__()
        # The scenarios document this map was read from, kept so rendering it writes each unchanged line back;
        # None for a map read from a story map.
        self.scenario_document: Optional[ReadScenarioDocument] = None
        # The lines before its first epic, when it was read from an outline story map; None for a map read otherwise.
        self.outline: Optional[OutlineLines] = None

    def opened_from(self, path: "Path", project: "Path") -> "MarkdownStoryMap":
        """The story map the markdown file at path holds by itself, each node naming the file from project, and, for a
        story map, the increments of the thin slice beside it: the map an edit writes back to path. A scenarios file
        keeps its own lines and no increments."""
        path = Path(path).resolve()
        story_map = self._parsed_file(text_at(path), path_from(Path(project).resolve(), path))
        if story_map.scenario_document is None:
            story_map.slicing = ThinSlice.from_folder(path.parent, story_map, project)
        return story_map


    def read_file(self, path: "Path", project: "Path", on_file: OnFile = None) -> "MarkdownStoryMap":
        """The story map in the markdown file at path, with the scenarios files and the thin slice beside it, each node
        naming its file as a path from project, so a rule hit points at the file a reader opens; empty when the file
        holds no epic."""
        return self._read_at(Path(path), project, on_file)

    def with_scenarios_of(self, path: "Path", project: "Path", files: List["Path"]) -> "MarkdownStoryMap":
        """The story map in the markdown file at path, each story given the scenarios only those of files its
        scenarios are written in give it (``read_file`` reads every scenarios file beside it), each epic the headings
        they are written under, and a story the map does not hold kept as one only they specify: what a refresh that reads some stories' files again takes those
        stories' places and scenarios from, every other story keeping the parts the graph holds (*StoriesReadAgain*).
        Reading all 160 scenarios files of this repository took 3 s of a story test refreshed by hand (card
        2f5349326f11)."""
        story_map = self.opened_from(path, project)
        base = Path(project).resolve()
        written = StoryMapFiles(Path(path).resolve().parent).scenario_files_among(Path(file).resolve() for file in files)
        sections = [
            section
            for file in written
            for section in ScenarioFileReading(text_at(file), path_from(base, file), MarkdownScenario).read()
        ]
        story_map._give_scenarios(sections)
        story_map._keep_tree_headings(sections)
        return story_map

    def read_folder(self, folder: "Path", project: "Path", on_file: OnFile = None) -> Optional["MarkdownStoryMap"]:
        """The markdown story maps folder holds (``StoryMapFiles.markdown_below``), merged, with the scenarios files
        and the thin slice beside them, each node naming its file as a path from project; none when it holds none."""
        merged = self._read_at(Path(folder), project, on_file)
        return merged if merged.epics else None

    def _read_at(self, root: "Path", project: "Path", on_file: OnFile) -> "MarkdownStoryMap":
        merged = type(self)()
        with merged.batch_schema_sync():
            merged._read_workspace(Path(root).resolve(), Path(project).resolve(), on_file)
        return merged

    def _read_workspace(self, root: Path, base: Path, on_file: Optional[Callable[[str], None]]) -> None:
        """The story map in the file root, or the markdown story maps root holds, each node naming its file from base,
        then the scenarios and thin slice beside them."""
        for md_path in [root] if long_path(root).is_file() else StoryMapFiles(root).markdown_below():
            rel = path_from(base, md_path)
            if on_file is not None:
                on_file(rel)
            self._take_map(self._parsed_file(text_at(md_path), rel), rel)
        if not self.epics:
            return
        workspace = root.parent if long_path(root).is_file() else root
        self._attach_markdown(workspace, on_file=on_file, base=base)

    def _parsed_file(self, text: str, file: str) -> "MarkdownStoryMap":
        """The map text, the markdown file called file, holds, each node naming file, keeping text as one of its
        sources. Text that does not read is a MarkdownParseError naming the file."""
        try:
            parsed = self.parse(text, file)
        except MarkdownParseError as err:
            raise MarkdownParseError(f"{file}: {err}") from err
        parsed.sources.add(file, text)
        return parsed

    def _take_map(self, parsed: "MarkdownStoryMap", file: str) -> None:
        """Take parsed's epics and sources onto this map, which names file as its own when it names none yet."""
        self.sources.take(parsed.sources)
        for epic in list(parsed.epics):
            self.epics.append(epic)
        if not self.has_source_file:
            self.source = source_at(file, 1)

    def _attach_markdown(self, root: Path, on_file: Optional[Callable[[str], None]] = None, base: Optional[Path] = None) -> None:
        sections = ScenarioFiles(root, base).sections(MarkdownScenario, on_file)
        self._give_scenarios(sections)
        self._keep_tree_headings(sections)
        if not self.increments and StoryMapFiles(root).thin_slicing() is not None:
            # Each increment names its thin slice from base, as every other node of the map names its file.
            self.slicing = ThinSlice.from_folder(root, self, base or root)

    def _give_scenarios(self, sections: List[StorySection]) -> None:
        """Give each story of this map the scenarios of sections that specify it, and keep each story the rest specify
        as one this map does not hold."""
        placed = self.descendants.stories()
        for story in placed:
            story.load_scenarios(sections)
        # A story's path as read, worked out once: nothing read here moves a story the map places.
        paths = [(story, story.path_by(None)) for story in placed]
        self._keep_unplaced([section for section in sections if not any(section.names(story, path) for story, path in paths)])

    def _keep_tree_headings(self, sections: List[StorySection]) -> None:
        """Keep on each epic or sub-epic of this map the heading a scenarios file is written under when that heading
        writes it (``# Sub-epic: Pay``): at the epic's path, which the file's folders under ``story_tests`` give
        (``TreeHeading.path``), never its name alone; a heading whose file is outside ``story_tests`` is kept on no
        epic."""
        epics = [(epic, epic.path_by(None)) for epic in self.descendants.epics()]
        for section in (section for section in sections if section.tree_heading is not None and section.tree_heading.path):
            for epic in (epic for epic, path in epics if path == section.tree_heading.path):
                epic.headings.add(section.file, section.tree_heading.line)

    def _keep_unplaced(self, sections: List[StorySection]) -> None:
        """Keep the story each of sections specifies as one this map does not hold, once for each name, with the
        scenarios of every section headed with that name, read where the first of them stands in its scenarios file. A
        section with no scenarios specifies nothing, so it keeps no story. Each is marked as not on the story map and
        placed under the epic or sub-epic of this map its scenarios file's folders under ``story_tests`` name, the
        deepest the map holds, so the map read, its tools and the graph give it one path (issue 296); one whose folders
        name no epic of the map is kept under none (``unplaced_stories``)."""
        epics = {epic.path_by(None): epic for epic in self.descendants.epics()}
        # Each story kept's path as read, worked out once as it is kept: nothing read here moves it.
        kept: List[tuple] = [(story, story.path_by(None)) for story in self.unplaced_stories]
        for section in sections:
            if not section.scenarios or any(section.names(story, path) for story, path in kept):
                continue
            holder = _nearest_epic(section.path, epics)
            story = self.story_class(section.name.strip(), len(holder.stories if holder is not None else self.unplaced_stories) + 1)
            story.source = source_at(section.file, section.line)
            story.set_fact(NOT_ON_STORY_MAP, True)
            if holder is not None:
                holder.stories.append(story)
            else:
                self.unplaced_stories.append(story)
            story.load_scenarios(sections)
            kept.append((story, story.path_by(None)))

    # -- Uniform Callable Surface ----------------------------------------------

    def save(self) -> str:
        return self.render(self)

    def scenarios_files(self, folder: str) -> Dict[str, str]:
        """The scenarios file of each story that has scenarios, by its path under folder, as the scenarios fidelity
        declares it: named for the story, in the folder of the sub-epic that holds it, or of the epic when the epic
        holds it itself (``{folder}/{epic}/{sub-epic}/{story_snake}_story.test.md``)."""
        files: Dict[str, str] = {}
        pending = [(epic, f"{folder}/{epic.slug}") for epic in self.epics]
        while pending:
            epic, epic_folder = pending.pop(0)
            for story in epic.stories:
                if story.scenarios:
                    files[f"{epic_folder}/{story.slug.replace('-', '_')}{_SCENARIOS_FILE_SUFFIX}"] = story.scenarios_text()
            pending.extend((child, f"{epic_folder}/{child.slug}") for child in epic.epics)
        return files

    def draws_links_from(self, files: List[Path]) -> bool:
        """A story map written as markdown links its stories when every file is a story map; a scenarios file is
        written back as it was read, with no link of the map's."""
        return bool(files) and all(is_story_map_file(file) for file in files)

    def draws_links_of(self, model: StoryMap) -> bool:
        """Whether model is written as a story map, whose stories link to their files, rather than as the scenarios
        document it was read from."""
        return not (isinstance(model, MarkdownStoryMap) and model.scenario_document is not None)

    def render(self, canonical: StoryMap, written: Written = Written()) -> str:
        """Write canonical, copied into a markdown map when it is in another format. Written in a folder, each story
        that has its own markdown file there links to it; a story with no file stays plain text."""
        story_map = canonical if isinstance(canonical, MarkdownStoryMap) else self.copy_of(canonical)
        document = story_map.scenario_document
        if document is not None:
            return document.text()
        previous = written.previous or None
        links = StoryMapLinks(written.folder) if written.folder is not None else None
        replaced = self._replaced_outline(previous)
        # A map read with no lines of its own, as from a drawing, written over a story map, takes that map's layout.
        over_map = replaced is not None and story_map.outline is None
        if replaced is not None:
            replaced.lend_to(story_map)
        return self._map_text(story_map, links, previous, over_map)

    def _map_text(self, story_map: "MarkdownStoryMap", links: Optional[StoryMapLinks], previous: Optional[str], over_map: bool = False) -> str:
        """story_map as headings and bullets, or as an outline: with the lines it was read with above its first epic and
        after its last node, as the story map it is written over (over_map) laid them out; else, at discovery, inside
        the story map document. A map written over a story map is never wrapped in a new document, which would add a
        title and a scope boundary the person did not write."""
        if not self._should_render_outline(story_map, previous) and not self._is_discovery_story_map(story_map):
            return "\n".join(line for epic in story_map.epics for line in epic.heading_lines(1, links))
        body = "\n".join(line for epic in story_map.epics for line in epic.outline_lines(1, links))
        if story_map.outline is not None and (story_map.outline.lines or story_map.outline.after):
            # A map read with lines above its first epic or after its last node is written back with them, as it was
            # laid out; a map read from a format that holds no title, such as a drawing, has the lines of the file it
            # replaces.
            return "\n".join([*_outlined(story_map, None), body, *story_map.outline.after]) + "\n"
        if over_map:
            return body + "\n"
        if self._is_discovery_story_map(story_map):
            return self._wrap_story_map_document(body, previous)
        return body

    def _replaced_outline(self, previous: Optional[str]) -> Optional[ReplacedOutline]:
        """The outline story map this render writes over, whose words a format that holds none, such as a drawing, gets
        back; none when it replaces no file, a sketch, or a map in another notation."""
        if not previous or _SKETCH_SECTION in previous.lower() or not is_outline(previous.splitlines()):
            return None
        # Read as a file, so each node names the line it was read on, which finds the node read last.
        return ReplacedOutline(MarkdownStoryMap().parse(previous, "story-map.md"))

    def _should_render_outline(self, story_map: "MarkdownStoryMap", previous: Optional[str]) -> bool:
        """Outline notation is for documents already written that way, or that carry estimates,
        actors, or epics three deep, which headings and bullets cannot hold. An epic with sub-epics
        renders as headings."""
        if previous and is_outline(previous.splitlines()):
            return True
        # Headings put a top-level epic's own stories nowhere, so a map with any is written as an outline.
        if any(epic.stories_on_the_map for epic in story_map.epics):
            return True
        return any(
            self._sub_tree_has_outline_signal(epic) for epic in story_map.epics
        )

    def _sub_tree_has_outline_signal(self, sub: MarkdownEpic) -> bool:
        if getattr(sub, "estimate", ""):
            return True
        if any(story.actors for story in sub.stories):
            return True
        if any(nested.epics for nested in sub.epics):
            return True
        for nested in sub.epics:
            if self._sub_tree_has_outline_signal(nested):
                return True
        return False

    def _is_discovery_story_map(self, story_map: "MarkdownStoryMap") -> bool:
        return not any(story.scenarios or story.backgrounds for story in story_map.descendants.stories())

    def _wrap_story_map_document(self, body: str, previous: Optional[str]) -> str:
        document = DiscoveryDocument("story-map", "Story Map", previous or "")
        scope = [
            "---",
            "",
            "## Scope boundary",
            "",
            "**In scope:** see sketch increments and detailed themes",
            "**Out of scope:** themes not yet moved to specification",
            "",
        ]
        return "\n".join(document.lines(body) + scope)

    def parse(self, text: str, file: str = "") -> "MarkdownStoryMap":
        """The story map text writes. Read from file, each epic, sub-epic, story, and scenario names the line it was
        read on, as it is read."""
        if not isinstance(text, str) or text.strip() == "":
            return MarkdownStoryMap()
        if not self._looks_like_scenario_document(text.splitlines()) and not is_outline(text.splitlines()):
            # An outline keeps the links in its prose; its reading takes them off the names it reads.
            text = unlink(text)
        lines = text.splitlines()
        if self._looks_like_scenario_document(lines):
            return self._scenario_document_map(text, file)
        if not has_map_structure(lines):
            raise MarkdownParseError("Not a valid Markdown story map: no recognised structure found")
        return read_map(self, lines, file)

    def _looks_like_scenario_document(self, lines: List[str]) -> bool:
        """Whether lines are a scenarios file's: scenario headings with a step under one, or under the scenarios
        template's front matter, which a story's first scenario, added before its steps, is written under (card
        a5840c73b538)."""
        if is_outline(lines):
            return False
        has_scenario = any(SCENARIO_HEADING.match(line) for line in lines)
        has_clause = any(line.strip().startswith(("*Given*", "*When*", "*Then*")) for line in lines)
        return has_scenario and (has_clause or SCENARIOS_ARTIFACT in FrontMatter("\n".join(lines)).fields.get("artifact", ""))

    def _scenario_document_map(self, text: str, file: str) -> "MarkdownStoryMap":
        """Stories with their backgrounds and scenarios. The document keeps every line in place,
        so rendering it writes it back; a heading or step changed on the model is written anew."""
        reading = ScenarioFileReading(text, file or "story-scenarios.md", MarkdownScenario)
        reading.read()
        story_map = MarkdownStoryMap()
        epic, holder = self._scenario_document_epics(reading, file)
        for line in reading.document_lines:
            self._take_section(line, holder, file)
        if not holder.stories:
            return story_map
        if holder is not epic:
            epic.epics.append(holder)
        story_map.epics.append(epic)
        if reading.tree_heading is not None:
            reading.tree_heading.node = holder
        story_map.scenario_document = ReadScenarioDocument(reading.document_lines, holder, reading.tree_heading, MarkdownStory)
        return story_map

    def _scenario_document_epics(self, reading: ScenarioFileReading, file: str) -> tuple["MarkdownEpic", "MarkdownEpic"]:
        """The epic a scenarios document sits under and the epic that holds its stories, both read at the document's
        tree heading: one epic when the heading names an epic, else a Stories epic holding the sub-epic the heading
        names. The holder takes the document's examples themselves, each the example its row writes, so an edit of one
        is written at its row."""
        level, name = reading.tree_heading.said if reading.tree_heading is not None else ("sub-epic", "Scenarios")
        epic = MarkdownEpic(name if level.lower() == "epic" else "Stories", 1)
        holder = epic if level.lower() == "epic" else MarkdownEpic(name, 1)
        epic.written = holder is epic
        read_at(epic, file, reading.tree_heading_line)
        read_at(holder, file, reading.tree_heading_line)
        if reading.document_examples is not None:
            holder.examples = Examples(holder)
            for name, example in reading.document_examples.items():
                holder.examples[name] = example
        return epic, holder

    def _take_section(self, line: ReadLine, holder: MarkdownEpic, file: str) -> None:
        """A story section of a scenarios document becomes a story on holder, which the document then holds in its
        place, read with the section's lines and named by its heading."""
        if not isinstance(line, HeldLines) or not isinstance(line.node, StorySection):
            return
        section = line.node
        story = MarkdownStory(section.name, len(holder.stories) + 1, StoryType.USER)
        read_at(story, file, section.line)
        section.give_notes(story)
        story.backgrounds = section.backgrounds_written
        for scenario in section.scenarios:
            story.scenarios.append(scenario)
        if section.heading_line is not None:
            section.heading_line.node = story
        story.read_lines = section.lines
        holder.stories.append(story)
        line.node = story


def _nearest_epic(story_path: str, epics: Dict[str, Epic]) -> Optional[Epic]:
    """The epic of epics, by the path each is read at, that the story at story_path, the path its scenarios file's
    folders under ``story_tests`` and its name give (``story_path_in``), sits under: the one at the folders' whole path,
    else at the folder above, and so on up; none when story_path is empty or names no epic of them."""
    folders = story_path.split("/")[:-1] if story_path else []
    return next((epics[path] for path in ("/".join(folders[:count]) for count in range(len(folders), 0, -1)) if path in epics), None)
