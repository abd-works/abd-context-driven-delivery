"""SectionLines. The lines a scenarios file writes one story or one scenario on, edited line by line: its background, its
note, the columns of its examples table and the links their header and cells write, so every other line of the file stays
as a person wrote it. EpicLines does the same for the estimate a story map writes under an epic."""

from __future__ import annotations

import re
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple

from harness.annotations.name import Name
from harness.graph.node_links import LinkText

from cdd_guidance.practices.stories.model.estimate_line import as_estimate, counts_stories, estimate_line, estimate_on
from cdd_guidance.practices.stories.model.markdown.links import LINK, unlink
from cdd_guidance.practices.stories.model.markdown.map_reading import closes_estimates, estimate_places, heads_epic, heads_outline
from cdd_guidance.practices.stories.model.markdown.markup import STEP_LINE, STEP_OPENED, TABLE_LINE, strip_markup, table_cells, table_line
from cdd_guidance.practices.stories.model.markdown.scenario_file import HEADING_PATTERN, ends_story_notes, heading_of
from cdd_guidance.practices.stories.model.markdown.scenario_parts import ExamplesTable
from cdd_guidance.practices.stories.model.outline_runs import column_renamed_in, columns_named
from cdd_guidance.practices.stories.model.story_map import SHARED_BACKGROUND
from cdd_guidance.practices.stories.model.step_terms import StepTerms, TermNotInStep

_LINE_BREAK = "  "
_NOTE = re.compile(r"^>\s?")
# What opens a step written as a bullet, up to its keyword.
_BULLET = re.compile(r"^\s*[-*]\s+(?=(?:Given|When|Then|And|But)\b)", re.IGNORECASE)
# A step of a background: what is given, or what goes on with it.
_GIVEN_STEP = re.compile(r"^\s*(?:\*(?:Given|And|But)\*|[-*]\s+(?:Given|And|But)\b)", re.IGNORECASE)
# A line under a Background heading that says what is given in marks no scenarios file is read with: none, ``**Given**``,
# or ``- *Given*``.
_GIVEN_UNREAD = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?[*_]{0,3}(?P<keyword>Given|And|But)[*_]{0,3}\s+(?P<text>\S.*?)\s*$")
_FENCE = "```"
# The fence that opens the call graph of the steps above it, as a scenarios file is read (*RealizationFence*).
_REALIZATION = re.compile(r"^\s*```\s*(?:realization|call-graph)?\s*$", re.IGNORECASE)
# The line that opens and closes a file's front matter.
_FRONT_MATTER = "---"


class ColumnsNamed(NamedTuple):
    """A line of a scenario that names columns of an Examples table, ``<copies>`` or ``{copies}``: its number, what it
    says and the columns."""

    number: int
    line: str
    columns: List[str]


class SectionLinesRefused(ValueError):
    """An edit of a section names something its lines do not write, such as a column no table of it has."""


class TablePlace(NamedTuple):
    """Where one examples table is written: the heading of the group above it, empty for none, the lines of its
    header and of its last row, and the target of each link to the class it holds the examples of, which its group's
    heading writes, else its first column's header (*ExamplesTable* ``heading_links``)."""

    group: str
    header: int
    last: int
    targets: Tuple[str, ...] = ()

    def is_of(self, group: str) -> bool:
        """Whether this is the table group names: by the target of a link group writes, so a table headed by a link
        to a class is found whatever words either link says (``graph-identity``), else by its group heading's words."""
        named = link_targets(group)
        return bool(named & set(self.targets)) if named else self.group == group


def link_targets(written: str) -> set:
    """The target of each markdown link written holds, as written."""
    return {found.group(2).strip() for found in LINK.finditer(written)}


class GivenLines(NamedTuple):
    """Where one given of a background is written: its line, the last line of the tables and the fences of its own right
    under it, and the first and last line of the ```realization block under it, the setup of every given since the block
    before, none when no such block follows."""

    line: int
    last: int
    realization: Optional[Tuple[int, int]] = None


class GivenNotRead(NamedTuple):
    """A line under a Background heading that says what is given, its number in the file and as it is written, whose marks
    are not those a step is read by, so the Background is read without it."""

    number: int
    line: str

    @property
    def said(self) -> str:
        found = _GIVEN_UNREAD.match(self.line)
        return (f"line {self.number}, `{self.line.strip()}`, stands under a Background heading and is not read as a given, since its marks are not those of a step: "
                f"write it as `*{found['keyword']}* {found['text']}`, and each given like it, then ask again")


class BackgroundLines:
    """*BackgroundLines* are the lines of a scenarios file one background is written on: its heading, the line heading
    counted from 1, and its givens, each counted from 0 as they are written. A story's go on to its next heading, whatever
    stands between them; a scenario's own end at the blank line before the scenario's steps. Each edit changes lines,
    those of the whole file, in place, and leaves what a person wrote that is no given."""

    def __init__(self, lines: List[str], heading: int, of_scenario: bool) -> None:
        self._lines = lines
        self._heading = heading - 1
        self._of_scenario = of_scenario

    def renamed(self, name: str) -> None:
        self._lines[self._heading] = f"{self._lines[self._heading].split(':', 1)[0]}: {name}"

    def taken(self) -> None:
        """Take it out, with its givens, the tables and blocks under them, and the blank lines they leave."""
        givens = self._givens
        self._taken_out({self._heading, *(at for given in givens for at in self._lines_of(given)), *(at for given in givens for at in self._realization_of(given))})

    def given_said(self, at: int, text: str) -> None:
        """Write text as what the given at at says, its keyword kept."""
        line = self._given(at).line
        self._lines[line] = _said(self._lines[line], text)

    def given_put(self, after: int, keyword: str, text: str) -> None:
        """Put in a given saying text after the one at after, written as that one is, in italics or as a bullet: above the
        ```realization block under it, which sets up the givens above it."""
        above = self._given(after)
        bullet = _BULLET.match(self._lines[above.line])
        written = f"{bullet.group(0)}{keyword} {text}" if bullet else _steps_written([(keyword, text)])[0]
        at = above.last + 1
        self._lines[at:at] = [written] if above.last == above.line else ["", written]
        self._broken([above.line, at, at + 1])

    def givens_taken(self, at: int, count: int) -> List[Tuple[int, str]]:
        """Take out count givens from the one at at, each with the tables and blocks of its own under it. The
        ```realization block under several givens, which sets them all up, stays until the last of them goes: answer its
        lines, by their numbers in the file as it then is, since some may set up what was taken out."""
        givens = self._givens
        taken = givens[at:at + count]
        out = {line for given in taken for line in self._lines_of(given)}
        left: List[int] = []
        for held in self._set_up_together(givens):
            if all(given in taken for given in held):
                out.update(self._realization_of(held[-1]))
            elif any(given in taken for given in held):
                left = [line for line in self._realization_of(held[-1])[1:-1] if self._lines[line].strip()]
        above = givens[at - 1].line if at else None
        before = [(line, self._lines[line]) for line in left]
        from_end = len(self._lines)
        self._taken_out(out)
        if above is not None:
            self._broken([above])
        # Every line taken out, and the blank lines with it, stood above the block that stays.
        return [(line + 1 - (from_end - len(self._lines)), text) for line, text in before]

    def _given(self, at: int) -> GivenLines:
        givens = self._givens
        if at >= len(givens):
            raise SectionLinesRefused(f"its Background writes {len(givens)} givens under line {self._heading + 1}, and the one to edit is not among them")
        return givens[at]

    def _lines_of(self, given: GivenLines) -> range:
        return range(given.line, given.last + 1)

    def _realization_of(self, given: GivenLines) -> range:
        return range(given.realization[0], given.realization[1] + 1) if given.realization is not None else range(0)

    def _set_up_together(self, givens: List[GivenLines]) -> List[List[GivenLines]]:
        """givens, those one ```realization block sets up together."""
        groups: List[List[GivenLines]] = [[]]
        for given in givens:
            groups[-1].append(given)
            if given.realization is not None:
                groups.append([])
        return [group for group in groups if group]

    def _taken_out(self, out: "set[int]") -> None:
        """Take the lines out, with the blank lines after each stretch of them when one stands before it already."""
        kept: List[str] = []
        after_cut = False
        for at, line in enumerate(self._lines):
            if at in out:
                after_cut = True
                continue
            if after_cut and not line.strip() and (not kept or not kept[-1].strip()):
                continue
            after_cut = False
            kept.append(line)
        self._lines[:] = kept

    def _broken(self, steps: List[int]) -> None:
        """End each of steps that writes a step in italics in a line break when another step follows it, and in none
        when none does."""
        for at in steps:
            if at < len(self._lines) and STEP_LINE.match(self._lines[at]):
                follows = at + 1 < len(self._lines) and _is_step(self._lines[at + 1])
                self._lines[at] = self._lines[at].rstrip() + (_LINE_BREAK if follows else "")

    @property
    def _givens(self) -> List[GivenLines]:
        """Each given with what stands under it."""
        found: List[GivenLines] = []
        at = self._heading + 1
        while at < len(self._lines) and not heading_of(self._lines[at])[0]:
            line = self._lines[at]
            fence = _fence_at(self._lines, at)
            if fence is not None:
                is_realization = _REALIZATION.match(line) is not None
                if found and is_realization:
                    found[-1] = found[-1]._replace(realization=(at, fence))
                elif found and found[-1].realization is None:
                    found[-1] = found[-1]._replace(last=fence)
                if is_realization and self._of_scenario and found and not self._lines[at - 1].strip():
                    break
                at = fence + 1
                continue
            if _is_step(line):
                if not _GIVEN_STEP.match(line):
                    break
                found.append(GivenLines(at, at))
            elif TABLE_LINE.match(line) and found and found[-1].realization is None:
                found[-1] = found[-1]._replace(last=at)
            elif found and not line.strip() and self._of_scenario and (at + 1 >= len(self._lines) or not self._lines[at + 1].strip().startswith(_FENCE)):
                break
            at += 1
        return found


def _is_step(line: str) -> bool:
    """Whether line writes a step, in italics or as a bullet, as a scenarios file is read."""
    return bool(STEP_LINE.match(line) or _BULLET.match(line))


def _column_name(text: str) -> str:
    """The name of a column, as a table's header or a step writes it, without its marks."""
    return strip_markup(text).strip("`<>{} ")


def _fence_at(lines: List[str], at: int) -> Optional[int]:
    """The last line of the fence that opens at line at; none when none does, or it never closes."""
    if not lines[at].strip().startswith(_FENCE):
        return None
    return next((each for each in range(at + 1, len(lines)) if lines[each].strip().startswith(_FENCE)), None)


def _fence_after(lines: List[str], at: int) -> int:
    """The last line of the fence under the step at line at, else at."""
    opened = next((each for each in (at + 1, at + 2) if each < len(lines) and lines[each].strip().startswith(_FENCE)), None)
    if opened is None or any(lines[each].strip() for each in range(at + 1, opened)):
        return at
    return next((each for each in range(opened + 1, len(lines)) if lines[each].strip().startswith(_FENCE)), at)


class SectionLines:
    """*SectionLines* are the lines of a scenarios file, and the section of them one story or scenario is written on: from
    its heading, the line heading counted from 1, to the next story or scenario, a story's own ending where its
    Behaviors or its first scenario begins. Each edit changes ``lines`` in place; ``text`` is the file as edited."""

    def __init__(self, text: str, heading: int) -> None:
        self._ending = "\r\n" if "\r\n" in text else "\n"
        self.lines = text.splitlines()
        self.heading = heading - 1
        self.level = _level(self.lines[self.heading])
        self.is_scenario = heading_of(self.lines[self.heading])[0] == "scenario"

    @property
    def text(self) -> str:
        return self._ending.join(self.lines) + self._ending

    @property
    def end(self) -> int:
        """The line just after its last."""
        for at in range(self.heading + 1, len(self.lines)):
            kind, level = heading_of(self.lines[at])[0], _level(self.lines[at])
            if kind in ("story", "scenario") or (self.is_scenario and kind != "background" and 0 < level < self.level):
                return at
            if not self.is_scenario and kind == "heading" and ends_story_notes(self.lines[at]):
                return at
        return len(self.lines)

    ## its background

    def given_not_read(self, background: str = "") -> Optional[GivenNotRead]:
        """The first line under a Background heading of the section, the one whose name the slug background spells when it
        is given, that says what is given in marks no step is read by; none when each is read."""
        heads = False
        at = self.heading + 1
        while at < self.end:
            kind, match = heading_of(self.lines[at])
            fence = _fence_at(self.lines, at)
            if kind:
                name = (match.group(1) if kind == "story-background" else None) or SHARED_BACKGROUND
                heads = kind in ("background", "story-background") and background in ("", Name(name).title_slug)
            elif heads and fence is None and _GIVEN_UNREAD.match(self.lines[at]) and not _is_step(self.lines[at]):
                return GivenNotRead(at + 1, self.lines[at])
            at = (fence if fence is not None else at) + 1
        return None

    def background_put(self, name: str, givens: List[Tuple[str, str]]) -> None:
        """Put in a background called name, its givens each a keyword and what it says: a scenario's under its heading and
        what is said there, before its steps; a story's after its notes and its examples, before its scenarios. Refused
        when it has one already whose givens are not read, which would stand beside it."""
        unread = self.given_not_read()
        if unread is not None:
            raise SectionLinesRefused(unread.said)
        shared = self.is_scenario or name == SHARED_BACKGROUND
        heading = f"{'#' * min(self.level + 1, 6)} {'Background' if shared else f'Story Background: {name}'}"
        at = self._first_step if self.is_scenario else self.end
        self._put(at, [heading, "", *_steps_written(givens)])

    def background_at(self, heading: int) -> BackgroundLines:
        """The background headed at line heading, counted from 1."""
        return BackgroundLines(self.lines, heading, self.is_scenario)

    ## its note

    def note_written(self, note: str) -> None:
        """Write note quoted after its steps, in place of the note there; take that note out when note is empty."""
        steps = self._own_steps
        if not steps:
            raise SectionLinesRefused("it has no step for a note to be written after")
        noted = [at for at in range(steps[-1], self.end) if _NOTE.match(self.lines[at])]
        if noted:
            first, last = noted[0], noted[-1]
            while last + 1 < len(self.lines) and not self.lines[last + 1].strip():
                last += 1
            del self.lines[first:last + 1]
        if note.strip():
            self._put(_fence_after(self.lines, steps[-1]) + 1, [f"> {line}".rstrip() for line in note.strip().splitlines()])
        else:
            self._trimmed()

    @property
    def _own_steps(self) -> List[int]:
        """The line of each step of the scenario, those of a background of its own among them."""
        fenced, found = False, []
        for at in range(self.heading + 1, self.end):
            if self.lines[at].strip().startswith(_FENCE):
                fenced = not fenced
            elif not fenced and _is_step(self.lines[at]):
                found.append(at)
        return found

    @property
    def _first_step(self) -> int:
        steps = self._own_steps
        return steps[0] if steps else self.end

    ## whether its steps run through examples

    def made_plain(self) -> List[ColumnsNamed]:
        """Head it a scenario, not an outline, and take out each Examples heading with its tables, whose rows are gone,
        and the headings of their groups; every other line as it was, a step's own table and a block of code among them.
        Answer each line that still names a column of those tables, by its number once they are out."""
        self.refuse_table_under_no_heading()
        marks, _, name = self.lines[self.heading].partition("Scenario Outline")
        self.lines[self.heading] = f"{marks}Scenario{name}"
        going, columns = self._emptied_tables()
        for at in reversed(going):
            after = at + 1
            while after < len(self.lines) and not self.lines[after].strip():
                after += 1
            del self.lines[at:after]
        self._trimmed()
        named = [(at, [column for column in columns if column in {_column_name(each) for each in columns_named(self.lines[at])}]) for at in range(self.heading + 1, self.end)]
        return [ColumnsNamed(at + 1, self.lines[at].strip(), names) for at, names in named if names]

    def refuse_table_under_no_heading(self) -> None:
        """Refuse an edit of the scenario's examples when it is an outline whose steps name a column of a table that stands
        under no Examples heading: a scenarios file is read with no examples there, so the edit would leave that table
        behind or write a second one."""
        if not self.is_scenario or self.tables():
            return
        named = {_column_name(each) for at in self._own_steps for each in columns_named(self.lines[at])}
        at = next((at for at in self._first_lines_of_tables if named & {_column_name(cell) for cell in table_cells(self.lines[at]) or []}), None)
        if at is not None:
            raise SectionLinesRefused(f"its table on line {at + 1} stands under no Examples heading, so its lines are not read as examples: write {'#' * min(self.level + 1, 6)} Examples above it, then graph.refresh the file and send this again")

    @property
    def _first_lines_of_tables(self) -> List[int]:
        """The first line of each table of the section, whatever it stands under, but those of a fenced block."""
        found, at = [], self.heading + 1
        while at < self.end:
            if (fence := _fence_at(self.lines, at)) is not None:
                at = fence
            elif TABLE_LINE.match(self.lines[at]) and not TABLE_LINE.match(self.lines[at - 1]):
                found.append(at)
            at += 1
        return found

    def _emptied_tables(self) -> Tuple[List[int], List[str]]:
        """Each line of the section that writes its Examples headings, the tables under them that hold no row, and the
        headings of groups over those, in order; and the columns of the tables."""
        going, columns = [], []
        level, group, at = 0, None, self.heading + 1
        while at < self.end:
            line, fence = self.lines[at], _fence_at(self.lines, at)
            kind, _ = heading_of(line)
            depth = len(line) - len(line.lstrip("#"))
            if fence is not None:
                at = fence
            elif kind == "examples":
                going.append(at)
                level, group = depth, None
            elif kind:
                group = at if kind == "heading" and level and depth > level else None
                level = level if group is not None else 0
            elif level and TABLE_LINE.match(line):
                last = next((each for each in range(at, self.end) if not TABLE_LINE.match(self.lines[each])), self.end) - 1
                if last - at < 2:
                    columns += [_column_name(cell) for cell in table_cells(line) or []]
                    going += [*([group] if group is not None else []), *range(at, last + 1)]
                    group = None
                at = last
            at += 1
        return going, columns

    ## the examples its scenarios share

    def example_put(self, group: str, name: str, cells: Dict[str, str]) -> None:
        """Put in a row of the story's own Examples table of group, or of its only table when group is empty, saying
        cells, its name, when given, in the column that names each row (``example`` or ``name``, else the first): after
        that table's last row, under its columns; a table of a group the story has none of after its last table, under
        a heading of the group; the story's first under an Examples heading of its own after its notes, before its
        backgrounds and scenarios, as the scenarios template writes it. Refused for several tables and none named, a
        column the table does not have, a row that names no example, a name its naming cell says otherwise, and the
        name of another of the story's examples."""
        tables = [] if self.is_scenario else self.tables()
        found = [each for each in tables if each.is_of(group)] if group else tables
        if len(found) > 1:
            raise SectionLinesRefused(f"it writes several examples tables: name one of {', '.join(each.group or 'one under no group' for each in found)}")
        headers = self.headers(found[0]) if found else [*(["example"] if name and name not in cells.values() else []), *cells]
        unknown = [column for column in cells if column not in headers]
        if unknown:
            raise SectionLinesRefused(f"its table has no column {', '.join(unknown)}; its columns are {', '.join(headers)}")
        row = _row_named(headers, name, cells)
        if row[_naming_column(headers)] in self._names_in(tables):
            raise SectionLinesRefused(f"it already has an example called {row[_naming_column(headers)]}")
        written = [row[header] for header in headers]
        if found:
            self.lines.insert(found[0].last + 1, _row(written, self.lines[found[0].last]))
            return
        table = [_row(headers, ""), _row(["---"] * len(headers), ""), _row(written, "")]
        examples = next((at for at in range(self.heading + 1, self.end) if heading_of(self.lines[at])[0] == "examples"), None)
        if examples is None:
            grouped = [f"{'#' * min(self.level + 2, 6)} {group}", ""] if group else []
            notes_end = next((at for at in range(self.heading + 1, self.end) if ends_story_notes(self.lines[at])), self.end)
            self._put(notes_end, [f"{'#' * min(self.level + 1, 6)} Examples", "", *grouped, *table])
            return
        level = next((_level(self.lines[at]) for at in range(examples + 1, self.end) if heading_of(self.lines[at])[0] == "heading"), _level(self.lines[examples]) + 1)
        self._put(tables[-1].last + 1 if tables else examples + 1, [*([f"{'#' * min(level, 6)} {group}", ""] if group else []), *table])

    def _names_in(self, tables: List[TablePlace]) -> List[str]:
        """The name of each example the rows of tables write, in the column that names each."""
        names = []
        for table in tables:
            at = _naming_column(self.headers(table))
            place = self.headers(table).index(at)
            names.extend(strip_markup((table_cells(self.lines[row]) or [""] * (place + 1))[place]) for row in range(table.header + 2, table.last + 1))
        return names

    ## the columns of its examples tables

    def tables(self) -> List[TablePlace]:
        """Where each table under an Examples heading of the section is written, in order, as a scenarios file is read
        (*ExamplesTable*): a table of data under a step or in a note is none of them, nor is a line of a fenced block."""
        found: List[TablePlace] = []
        reading, at = ExamplesTable(), self.heading + 1
        while at < self.end:
            line = self.lines[at]
            if (fence := _fence_at(self.lines, at)) is not None:
                at = fence
            elif kind := heading_of(line)[0]:
                reading.heading(kind, _level(line), HEADING_PATTERN.match(line).group(2))
            elif reading.open and TABLE_LINE.match(line):
                last = next((each for each in range(at, self.end) if not TABLE_LINE.match(self.lines[each])), self.end) - 1
                class_named = " ".join(reading.group_links) or (table_cells(line) or [""])[0]
                found.append(TablePlace(reading.group, at, last, tuple(sorted(link_targets(class_named)))))
                at = last
            at += 1
        return found

    def table(self, group: str) -> TablePlace:
        """The table under the heading of group, or the only one when group is empty; refused when the section writes
        several and group names none of them."""
        self.refuse_table_under_no_heading()
        held = self.tables()
        found = [each for each in held if each.is_of(group)] if group else held
        if len(found) != 1:
            named = ", ".join(each.group or "one under no group" for each in held) or "none"
            raise SectionLinesRefused(f"it writes no one examples table {group!r}: its tables are {named}" if group or not held else f"it writes several examples tables: name one of {named}")
        return found[0]

    def headers(self, table: TablePlace) -> List[str]:
        return [strip_markup(cell) for cell in table_cells(self.lines[table.header]) or []]

    def column_put(self, group: str, name: str, before: str, said: Dict[str, str]) -> None:
        """Put a column called name in the table of group, before the column before, else last, saying for each example
        what said gives its name, else nothing. Refused when said names an example the table does not hold."""
        table, headers = self._table_for_column(group, name)
        at = self._column(headers, before) if before else len(headers)
        called = self._called(table)
        if unknown := [example for example in said if example not in called]:
            raise SectionLinesRefused(f"its table holds no example {', '.join(unknown)}; it holds {', '.join(called) or 'none'}")
        column = [name, "---", *(said.get(example, "") for example in called)]
        self._cells_rewritten(table, lambda line, cells: [*cells[:at], column[line - table.header], *cells[at:]])

    def column_renamed(self, group: str, name: str, new: str) -> None:
        """Call the column name of the table of group new, the link its header writes kept, and have each step of a
        scenario that names it name new, since an outline's step takes its value from the column it names."""
        table, headers = self._table_for_column(group, new)
        at = self._column(headers, name)
        self._cells_rewritten(table, lambda line, cells: [cell.replace(name, new, 1) if line == table.header and place == at else cell for place, cell in enumerate(cells)])
        for line in self._own_steps if self.is_scenario else []:
            self.lines[line] = column_renamed_in(self.lines[line], name, new)

    def column_moved(self, group: str, name: str, before: str) -> None:
        """Move the column name of the table of group just before the column before, else last."""
        table = self.table(group)
        headers = self.headers(table)
        at = self._column(headers, name)
        if before == name:
            raise SectionLinesRefused(f"{name} cannot be moved before itself")
        rest = [each for each in range(len(headers)) if each != at]
        to = rest.index(self._column(headers, before)) if before else len(rest)
        order = [*rest[:to], at, *rest[to:]]
        self._cells_rewritten(table, lambda line, cells: [*(cells[each] for each in order), *cells[len(headers):]])

    def column_taken(self, group: str, name: str) -> None:
        """Take the column name out of the table of group; refused when a step of a scenario takes its value from it, or
        when it is the only column."""
        table = self.table(group)
        headers = self.headers(table)
        at = self._column(headers, name)
        if len(headers) == 1:
            raise SectionLinesRefused(f"{name} is the only column of its table: remove its examples instead")
        if self.is_scenario and any(name in columns_named(self.lines[line]) for line in self._own_steps):
            raise SectionLinesRefused(f"a step takes its value from the column {name}: change what the step says first")
        self._cells_rewritten(table, lambda line, cells: [cell for place, cell in enumerate(cells) if place != at])

    def naming(self, column: str) -> List[ColumnsNamed]:
        """Each line that names column, ``<copies>`` or ``{copies}``, outside its tables: of a scenario's section; for a
        story, of its scenarios too, but for each whose own Examples table has a column of that name."""
        if self.is_scenario:
            return self._naming(column, self.heading + 1, self.end)
        ends = next((at for at in range(self.heading + 1, len(self.lines)) if heading_of(self.lines[at])[0] == "story"), len(self.lines))
        found = self._naming(column, self.heading + 1, self.end)
        for at in range(self.end, ends):
            if heading_of(self.lines[at])[0] == "scenario":
                scenario = SectionLines(self.text, at + 1)
                if not any(column in scenario.headers(table) for table in scenario.tables()):
                    found += scenario.naming(column)
        return found

    def _naming(self, column: str, first: int, last: int) -> List[ColumnsNamed]:
        return [ColumnsNamed(at + 1, self.lines[at].strip(), [column]) for at in range(first, last) if not TABLE_LINE.match(self.lines[at]) and column in columns_named(self.lines[at])]

    def _table_for_column(self, group: str, name: str) -> Tuple[TablePlace, List[str]]:
        """The table of group, and its columns, to be given one called name; refused when name says nothing or one of
        them is called so."""
        table = self.table(group)
        headers = self.headers(table)
        if not name:
            raise SectionLinesRefused("a column is called by a name")
        if name in headers:
            raise SectionLinesRefused(f"its table has a column {name} already")
        return table, headers

    ## one example of its tables

    def naming_of(self, example: str) -> str:
        """The column whose cell names example; empty when none does, as when its table names its examples by their
        place or by its group's heading."""
        table, at = self._row_of(example)
        cells = dict(zip(self.headers(table), (strip_markup(cell) for cell in table_cells(self.lines[at]) or [])))
        named_by = ("example", "name", *(["scenario"] if self.is_scenario else self.headers(table)[:1]))
        return next((column for column in named_by if cells.get(column)), "")

    def example_called(self, example: str, name: str) -> None:
        """Call example name, in the cell that names it. Refused when no cell names it."""
        naming, (table, at) = self.naming_of(example), self._row_of(example)
        if not naming:
            raise SectionLinesRefused(f"no cell of its row names {example}: its table names it by its place or its group")
        cells = table_cells(self.lines[at]) or []
        place = self.headers(table).index(naming)
        cells[place] = cells[place].replace(example, name, 1) if example in cells[place] else name
        self.lines[at] = _row(cells, self.lines[at])

    def cell_linked(self, example: str, out: str, into: str, words: str) -> None:
        """Lead a link of example's cells, but the one that names it, to another example: words, where a cell says them
        first, underlined and linked to into; each link to out taken off the words it links; or, given both, each link
        to out led to into. Refused when no cell says words outside a link, or links out."""
        _, at = self._row_of(example)
        naming, (table, _) = self.naming_of(example), self._row_of(example)
        cells, headers = table_cells(self.lines[at]) or [], self.headers(table)
        linkable = [place for place in range(len(cells)) if place >= len(headers) or headers[place] != naming]
        if not out and any(f"]({into})" in cells[place] for place in linkable):
            return
        changed = {}
        for place in linkable:
            terms = StepTerms(cells[place])
            try:
                changed[place] = terms.linked(words, into) if not out else terms.relinked(out, into, LinkText(f"[{words}]({into})")) if into else terms.unlinked(out)
            except TermNotInStep:
                continue
            if not out:
                break
        if not changed:
            raise SectionLinesRefused(f"no cell of {example} links {out}" if out else f"no cell of {example} says {words} outside a link, but for the one that names it: give the words a cell says, as [words](#path)")
        self.lines[at] = _row([changed.get(place, cell) for place, cell in enumerate(cells)], self.lines[at])

    def table_linked(self, example: str, out: str, into: str, words: str) -> None:
        """Lead the link that says which class the table of example holds the examples of: the one its group's heading
        writes, else its first column's header, as a scenarios file is read (*ExamplesTable* ``heading_links``); words,
        all the heading says when empty, linked to into, the link to out taken off, or, given both, led to into. Refused
        when the table is linked to another class already, or not to out."""
        table, _ = self._row_of(example)
        group = next((at for at in range(table.header - 1, self.heading, -1) if heading_of(self.lines[at])[0] == "heading"), None) if table.group else None
        cells = table_cells(self.lines[table.header]) or []
        in_group = group is not None and (LINK.search(self.lines[group]) is not None or LINK.search(cells[0]) is None)
        marks, said = HEADING_PATTERN.match(self.lines[group]).groups() if in_group else ("", cells[0])
        led = self._class_led(example, said.strip(), out, into, words)
        if in_group:
            self.lines[group] = f"{marks} {led}"
        else:
            self.lines[table.header] = _row([led, *cells[1:]], self.lines[table.header])

    def _class_led(self, example: str, said: str, out: str, into: str, words: str) -> str:
        """said, the heading of example's table, with its link to a class led as ``table_linked`` says."""
        held = LINK.search(said)
        if out:
            if f"]({out})" not in said:
                raise SectionLinesRefused(f"the heading of its table does not link {example} to {out}, so there is no link of it to change there; a step that links that class straight before {example} links it too, and step.unlink changes that")
            terms = StepTerms(said)
            return terms.relinked(out, into, LinkText(f"[{words}]({into})")) if into else terms.unlinked(out)
        if held is None:
            if words and words not in said:
                raise SectionLinesRefused(f"the heading of its table, {said}, does not say {words}: give words it says, as [words](#path), or the path alone to link all of it")
            return said.replace(words, f"[{words}]({into})", 1) if words else _linked(said, into)
        if f"]({into})" not in said:
            raise SectionLinesRefused(f"its table holds the examples of one class, and its heading links {held.group(0)} already: lead that link to this one with example.relink")
        return said

    def _row_of(self, example: str) -> Tuple[TablePlace, int]:
        """The table of the section that holds example, and the line its row is written on; refused when none does."""
        for table in self.tables():
            called = self._called(table)
            if example in called:
                return table, table.header + 2 + called.index(example)
        raise SectionLinesRefused(f"no examples table of it holds {example}")

    def _column(self, headers: List[str], name: str) -> int:
        if name not in headers:
            raise SectionLinesRefused(f"its table has no column {name}; its columns are {', '.join(headers)}")
        return headers.index(name)

    def _cells_rewritten(self, table: TablePlace, written: Callable[[int, List[str]], List[str]]) -> None:
        """Write each line of table as written answers it for its number and its cells, one for each column at least.
        Refused when an example would then be called by another name than its row gives it now, since its path, and every
        link to it, goes by that name."""
        called, width = self._called(table), len(self.headers(table))
        for at in range(table.header, table.last + 1):
            cells = table_cells(self.lines[at]) or []
            self.lines[at] = _row(written(at, [*cells, *[""] * (width - len(cells))]), self.lines[at])
        changed = next(((was, now) for was, now in zip(called, self._called(table)) if was != now), None)
        if changed:
            raise SectionLinesRefused(f"the example {changed[0]} would be called {changed[1]}, and each link to it goes by its name: rename the example, or keep the column that names it as it is")

    def _called(self, table: TablePlace) -> List[str]:
        """What a read of the file calls the example of each line of table after its header (*ExamplesTable*)."""
        reading = ExamplesTable()
        reading.open, reading.group = True, table.group
        before = sum(each.last - each.header - 1 for each in self.tables() if each.header < table.header)
        rows = [reading.row(self.lines[at]) for at in range(table.header, table.last + 1)][2:]
        return [reading.label(fields or {}, place, not self.is_scenario) for place, fields in enumerate(rows, start=before + 1)]

    ## its lines moved into another section

    def block(self, first: int, last: int) -> List[str]:
        """Take out the lines first to last, counted from 1, with the blank line after them when one parts them from the
        next, and answer them without it."""
        held = self.lines[first - 1:last]
        while held and not held[-1].strip():
            held.pop()
        after = last
        if after < len(self.lines) and not self.lines[after].strip() and first > 1 and not self.lines[first - 2].strip():
            after += 1
        del self.lines[first - 1:after]
        return held

    def _put(self, at: int, block: List[str]) -> None:
        """Put block in before line at, parted by one blank line from what is above and below it."""
        while at > 0 and not self.lines[at - 1].strip():
            at -= 1
        after = at
        while after < len(self.lines) and not self.lines[after].strip():
            after += 1
        self.lines[at:after] = ["", *block, *([""] if after < len(self.lines) else [])]

    def _trimmed(self) -> None:
        while self.lines and not self.lines[-1].strip():
            self.lines.pop()


class EpicLines:
    """*EpicLines* are the lines of a story map, and the one an epic's estimate is written on among them, as a read
    of the map finds it (``estimate_places``), the epic headed at line heading, counted from 1. A line the edit wrote
    over or took out that may have been a person's own bullet, since it counts no stories, is kept (``taken``), for the
    edit's answer to say."""

    def __init__(self, text: str, heading: int) -> None:
        self._ending = "\r\n" if "\r\n" in text else "\n"
        self.lines = text.splitlines()
        self.heading = heading - 1
        # The line number and text of each line the edit took out.
        self.taken: List[tuple] = []

    @property
    def text(self) -> str:
        return self._ending.join(self.lines) + self._ending

    def estimated(self, estimate: str) -> None:
        """Write estimate over the epic's estimate line, else on a line of its own after what is said under its heading;
        take the line out when estimate is empty."""
        end = next((at for at in range(self.heading + 1, len(self.lines)) if heads_epic(self.lines[at]) or closes_estimates(self.lines[at])), len(self.lines))
        written = estimate_places(self.lines).get(self.heading)
        if written is not None:
            held = estimate_on(self.lines[written])
            if not counts_stories(held) and held != as_estimate(estimate):
                self.taken.append((written + 1, self.lines[written]))
            self.lines[written:written + 1] = [estimate_line(estimate)] if estimate else []
            if not estimate and not self.lines[written - 1].strip() and written < len(self.lines) and not self.lines[written].strip():
                del self.lines[written]
            return
        if not estimate:
            return
        at = next((each for each in range(self.heading + 1, end) if heads_outline(self.lines[each])), end)
        while at > self.heading + 1 and not self.lines[at - 1].strip():
            at -= 1
        self.lines[at:at] = ["", estimate_line(estimate), *([""] if at < len(self.lines) and self.lines[at].strip() else [])]


def with_front_matter(text: str, front_matter: str) -> str:
    """text, a scenarios file's, opening with front_matter between its ``---`` lines, which are written when it gives
    none, in place of the front matter there; with none when it is empty."""
    ending = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    closing = next((at for at, line in enumerate(lines[1:], start=1) if line.strip() == _FRONT_MATTER), None) if lines and lines[0].strip() == _FRONT_MATTER else None
    body = lines[closing + 1:] if closing is not None else lines
    while body and not body[0].strip():
        body.pop(0)
    said = [line for line in front_matter.strip().splitlines() if line.strip() != _FRONT_MATTER]
    opened = [_FRONT_MATTER, *said, _FRONT_MATTER, ""] if said else []
    return ending.join([*opened, *body]) + ending


def _level(line: str) -> int:
    found = HEADING_PATTERN.match(line)
    return len(found.group(1)) if found is not None else 0


def _said(line: str, text: str) -> str:
    """line, a step's, saying text after its keyword, its line break kept."""
    return STEP_OPENED.match(line).group(0) + text.strip() + (_LINE_BREAK if line.endswith(_LINE_BREAK) else "")


def _steps_written(givens: List[Tuple[str, str]]) -> List[str]:
    """givens as step lines, every one another follows ending in a markdown line break, an And or a But indented under
    the given it continues."""
    lines = [f"{'' if keyword == 'Given' else '  '}*{keyword}* {text}" for keyword, text in givens]
    return [line + _LINE_BREAK if at + 1 < len(lines) else line for at, line in enumerate(lines)]


def _linked(words: str, target: str) -> str:
    """words as a link to target, the marks that underline a term kept around the link."""
    underlined = words.startswith("++") and words.endswith("++") and len(words) > 4
    return f"++[{words[2:-2]}]({target})++" if underlined else f"[{words}]({target})"


def _naming_column(headers: List[str]) -> str:
    """The column of a table of examples a story's scenarios share that names each row: its example or name column,
    else its first, as a scenarios file's reading names them (*ExamplesTable* ``label``)."""
    return next((header for header in ("example", "name") if header in headers), headers[0] if headers else "example")


def _row_named(headers: List[str], name: str, cells: Dict[str, str]) -> Dict[str, str]:
    """The cells of a new row of a table of examples under headers, by header, name written in the column that names
    each row; refused when that column would be empty, or already says another name."""
    row = {header: str(cells.get(header, "")) for header in headers}
    naming = _naming_column(headers)
    said = row[naming].strip()
    if name and said and said != name:
        raise SectionLinesRefused(f"its {naming} column names each example and says {said}, not {name}: give one name")
    row[naming] = name or said
    if not row[naming]:
        raise SectionLinesRefused(f"an example of it is named in its {naming} column: give the example a name")
    return row


def _row(cells: List[str], read: str) -> str:
    """cells as a table line, at the indent read was written at."""
    indent = read[: len(read) - len(read.lstrip())]
    return f"{indent}{table_line(cells)}"
