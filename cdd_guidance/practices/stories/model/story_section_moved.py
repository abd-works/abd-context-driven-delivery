"""StorySectionMoved: a story's section of a scenarios file it shares with the other stories of its sub-epic, taken out
of that file into the story's own scenarios file under the path a move to another epic gave it, so the folder still
gives the story its path (the graph-identity rule, card c2d6d17c39bf, #183). What the shared file writes above its
stories for all of them goes along where the section links it: each domain term whose link the section writes, each
Examples table holding an example the section links by its path, and the Background its scenarios start from. A part
no other story of the file links leaves the file with the section; one another story links too is copied."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from cdd_guidance.practices.stories.model.example_links import EXAMPLE_LINK
from harness.markdown.relative_links import relative_links_moved

_HEADING = re.compile(r"^(?P<marks>#{1,6})\s+(?P<words>.*?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
_STORY = re.compile(r"^Story(?!\s+Background\b)\s*[:\-]", re.IGNORECASE)
DOMAIN_TERMS = re.compile(r"^Domain terms$", re.IGNORECASE)
EXAMPLES = re.compile(r"^Examples$", re.IGNORECASE)
BACKGROUND = re.compile(r"^Background\b", re.IGNORECASE)
# A heading one level below Examples that heads no table: a Background or the domain terms written after the tables.
OTHER_THAN_TABLE = re.compile(r"^(Background\b|Domain terms$)", re.IGNORECASE)
# A heading of the section that its scenarios start at: what the shared Examples and Background go before.
_SCENARIOS_START = re.compile(r"^(Scenario|Scenario Outline|Background|Story Background|Behaviors)\b", re.IGNORECASE)
BULLET = re.compile(r"^\s*[-*]\s+")
_LINK_TARGET = re.compile(r"\]\((?P<target>[^)\s]+)\)")
# The heading level a story's own scenarios file writes its story at, and its Domain terms, Examples and Background.
STORY_LEVEL = 2


@dataclass(frozen=True)
class Heading:
    at: int
    level: int
    words: str


@dataclass
class _Block:
    """Lines start to end of the file, 0-based and end excluded, and what links them."""

    start: int
    end: int
    targets: set[str] = field(default_factory=set)


class StorySectionMoved:
    """The story headed at heading_line (1-based) of text, a scenarios file in old_folder, moved to its own scenarios
    file in new_folder, both folders from story_tests: its section, from its heading to the next heading of its level
    or above. Its path on the knowledge graph was old_story and is new_story; the shared Examples tables were the
    examples of old_parent, its sub-epic, each table by its heading words (``examples``, each example by the last name
    of its path). ``own_file`` is the story's own file; ``taken_out`` the lines that leave the shared file."""

    def __init__(self, text: str, heading_line: int, paths: tuple[str, str, str], folders: tuple[str, str], examples: dict[str, list[str]]) -> None:
        self._lines = text.splitlines(keepends=True)
        self._old_parent, self._old_story, self._new_story = paths
        self._old_folder, self._new_folder = folders
        self._headings = headings_in(self._lines)
        self._section = self._section_at(heading_line - 1)
        others = [self._section_of(heading) for heading in self._headings if _STORY.match(heading.words) and heading.at != self._section.start]
        self._others = "".join(line for block in others for line in self._lines[block.start:block.end])
        self._moved_text = "".join(self._lines[self._section.start:self._section.end])
        first_story = min((heading.at for heading in self._headings if _STORY.match(heading.words)), default=len(self._lines))
        self._terms = self._terms_above(first_story)
        self._tables = self._tables_above(first_story, examples)
        self._background = self._block_above(first_story, BACKGROUND)
        self._only_story = not others

    # -- what goes -------------------------------------------------------------------------------------------------

    def _terms_used(self) -> list[_Block]:
        return [term for term in self._terms if term.targets & _targets_of(self._moved_text)]

    def _tables_used(self) -> list[_Block]:
        linked = _example_paths_of(self._moved_text)
        return [table for table in self._tables if table.targets & linked]

    def _left(self, block: _Block, links: set[str]) -> bool:
        """Whether block leaves the shared file: no other story of it links it."""
        return not (block.targets & links)

    @property
    def examples_taken_out(self) -> set[str]:
        """The path on the knowledge graph of each example of a table that leaves the shared file."""
        others = _example_paths_of(self._others)
        return {path for table in self._tables_used() if self._left(table, others) for path in table.targets}

    @property
    def is_only_story(self) -> bool:
        """Whether the file heads no story but this one, so taking the story out leaves nothing of it."""
        return self._only_story

    @property
    def own_heading_line(self) -> int:
        """The line (1-based) its own file heads the story at."""
        return len(self._front_matter()) + 1

    @property
    def taken_out(self) -> list[tuple[int, int]]:
        """Each run of lines (1-based, first and last) that leaves the shared file, the last in the file first, so each
        is taken out in turn without moving the lines of those before it: the section, and each domain term, Examples
        table and the Background no other story links; their heading too when nothing is left under it."""
        blocks = [self._section_with_blanks_above()]
        terms, tables = self._terms_used(), self._tables_used()
        gone_terms = [term for term in terms if self._left(term, _targets_of(self._others))]
        gone_tables = [table for table in tables if self._left(table, _example_paths_of(self._others))]
        blocks.extend(self._with_heading(gone_terms, self._terms, DOMAIN_TERMS))
        blocks.extend(self._with_heading(gone_tables, self._tables, EXAMPLES))
        if self._background is not None and self._only_story:
            blocks.append(self._background)
        return sorted(((block.start + 1, block.end) for block in blocks if block.end > block.start), reverse=True)

    def _with_heading(self, gone: list[_Block], every: list[_Block], heading: re.Pattern) -> list[_Block]:
        """gone, and the heading above every when gone is all of them, with the lines between it and the first."""
        if not every or len(gone) < len(every):
            return gone
        above = next((head for head in reversed(self._headings) if head.at < every[0].start and heading.match(head.words)), None)
        return [_Block(above.at, every[0].start), *gone] if above is not None else gone

    def _section_with_blanks_above(self) -> _Block:
        """The section; when it runs to the end of the file, with the blank lines above its heading, so the file still
        ends on the line before them."""
        start = self._section.start
        if self._section.end == len(self._lines):
            while start > 0 and not self._lines[start - 1].strip():
                start -= 1
        return _Block(start, self._section.end)

    # -- the story's own file --------------------------------------------------------------------------------------

    @property
    def own_file(self) -> str:
        """The story's own scenarios file: the shared file's front matter, the story's heading at the level a story's
        own file writes it, the domain terms it links, the notes under its heading, the Examples tables it links and the
        Background, then its scenarios; each heading of the section as far below the story's as it was, each relative
        link reaching from the new folder what it reached, and each link to an example by its path naming the path it
        has now."""
        section = self._lines[self._section.start:self._section.end]
        shift = STORY_LEVEL - self._level_at(self._section.start)
        body = [shifted(line, shift) for line in section[1:]]
        heading = "#" * STORY_LEVEL + " " + _HEADING.match(section[0]).group("words") + "\n"
        start = self._scenarios_start(body)
        lines = [*self._front_matter(), heading, "\n"]
        lines.extend(self._own_terms_lines(body[:start]))
        lines.extend(self._examples_lines())
        lines.extend(self._background_lines())
        lines.extend(body[start:])
        text = "".join(lines).rstrip() + "\n"
        return self._links_named_anew(text)

    def joined_to(self, text: str) -> tuple[str, int]:
        """text, another scenarios file of the story's sub-epic, with the story's section put in after what it holds:
        the story's own file but its front matter (``own_file``), each heading moved to the level text writes its
        stories at, else the level a story's own file writes them at; and the line (1-based) it heads the story at
        there. A file with no text is the story's own file."""
        if not text.strip():
            return self.own_file, self.own_heading_line
        lines = self.own_file.splitlines(keepends=True)[len(self._front_matter()):]
        levels = (len(heading.group("marks")) for line in text.splitlines() if (heading := _HEADING.match(line)) and _STORY.match(heading.group("words")))
        shift = next(levels, STORY_LEVEL) - STORY_LEVEL
        above = text.rstrip() + "\n\n"
        return above + "".join(shifted(line, shift) for line in lines), above.count("\n") + 1

    def _front_matter(self) -> list[str]:
        """The shared file's front matter, with a blank line after it."""
        front, _below = front_matter_of(self._lines)
        return [*front, "\n"] if front else []

    def _scenarios_start(self, body: list[str]) -> int:
        """Where in body, the section under its heading, its scenarios start: its first Scenario, Background or
        Behaviors heading; its end when it has none."""
        fenced = False
        for at, line in enumerate(body):
            fenced = fenced != bool(FENCE.match(line))
            heading = _HEADING.match(line)
            if not fenced and heading and _SCENARIOS_START.match(heading.group("words")):
                return at
        return len(body)

    def _own_terms_lines(self, notes: list[str]) -> list[str]:
        """The notes under the story's heading with the domain terms it links: under its own Domain terms heading,
        after its last term, when it has one; else under a Domain terms heading of their own, above the notes."""
        terms = ["".join(self._lines[term.start:term.end]) for term in self._terms_used()]
        notes = [line for line in notes]
        while notes and not notes[0].strip():
            notes.pop(0)
        if not terms:
            return notes
        own = next((at for at, line in enumerate(notes) if (heading := _HEADING.match(line)) and DOMAIN_TERMS.match(heading.group("words"))), None)
        if own is None:
            return ["#" * (STORY_LEVEL + 1) + " Domain terms\n", "\n", *terms, "\n", *notes]
        last = own + 1
        while last < len(notes) and (not notes[last].strip() or BULLET.match(notes[last])):
            last += 1
        while last > own + 1 and not notes[last - 1].strip():
            last -= 1
        return [*notes[:last], *terms, *notes[last:]]

    def _examples_lines(self) -> list[str]:
        """The Examples tables it links, under an Examples heading one level below its story's, each table's heading
        one below that, as a story's own file writes its examples."""
        tables = self._tables_used()
        if not tables:
            return []
        lines = ["#" * (STORY_LEVEL + 1) + " Examples\n", "\n"]
        for table in tables:
            held = self._lines[table.start:table.end]
            shift = STORY_LEVEL + 2 - self._level_at(table.start)
            lines.extend(shifted(line, shift) for line in held)
            if held and held[-1].strip():
                lines.append("\n")
        return lines

    def _background_lines(self) -> list[str]:
        if self._background is None:
            return []
        held = self._lines[self._background.start:self._background.end]
        shift = STORY_LEVEL + 1 - self._level_at(self._background.start)
        lines = [shifted(line, shift) for line in held]
        return lines if lines and not lines[-1].strip() else [*lines, "\n"]

    def _links_named_anew(self, text: str) -> str:
        """text with each relative link reaching from the new folder what it reached from the old, the story's own
        folder moved with it, and each link to an example of the story, or of a table that went with it, by its new
        path."""
        text, _rewritten = relative_links_moved(text, self._old_folder, self._new_folder, self._old_story, self._new_story)
        tails = {tail for table in self._tables_used() for tail in table.targets}

        def path_now(link: re.Match) -> str:
            path, whole = link.group("path"), link.group(0)
            if path == self._old_story or path.startswith(f"{self._old_story}/"):
                return whole.replace(f"(#{path})", f"(#{self._new_story}{path[len(self._old_story):]})")
            if path in tails:
                return whole.replace(f"(#{path})", f"(#{self._new_story}/{path.rsplit('/', 1)[-1]})")
            return whole

        return EXAMPLE_LINK.sub(path_now, text)

    # -- reading the shared file -----------------------------------------------------------------------------------

    def _level_at(self, at: int) -> int:
        return next(heading.level for heading in self._headings if heading.at == at)

    def _section_at(self, at: int) -> _Block:
        heading = next((heading for heading in self._headings if heading.at == at and _STORY.match(heading.words)), None)
        if heading is None:
            raise ValueError(f"no Story heading at line {at + 1}")
        return self._section_of(heading)

    def _section_of(self, heading: Heading) -> _Block:
        """The lines from heading to the next heading of its level or above, or the end of the file."""
        end = next((each.at for each in self._headings if each.at > heading.at and each.level <= heading.level), len(self._lines))
        return _Block(heading.at, end)

    def _block_above(self, first_story: int, words: re.Pattern) -> _Block | None:
        """The block above the first story under a heading of words, to the next heading of its level or above."""
        heading = next((each for each in self._headings if each.at < first_story and words.match(each.words)), None)
        if heading is None:
            return None
        block = self._section_of(heading)
        return _Block(block.start, min(block.end, first_story))

    def _terms_above(self, first_story: int) -> list[_Block]:
        """Each domain term the Domain terms block above the first story lists, a bullet with the lines it carries on,
        with the link targets it writes; a term that writes none links nothing a section can be joined by."""
        block = self._block_above(first_story, DOMAIN_TERMS)
        if block is None:
            return []
        terms: list[_Block] = []
        for at in range(block.start + 1, block.end):
            line = self._lines[at]
            if BULLET.match(line):
                terms.append(_Block(at, at + 1, _targets_of(line)))
            elif terms and line.strip() and line[:1].isspace() and terms[-1].end == at:
                terms[-1].end, terms[-1].targets = at + 1, terms[-1].targets | _targets_of(line)
        return terms

    def _tables_above(self, first_story: int, examples: dict[str, list[str]]) -> list[_Block]:
        """Each table under the Examples heading above the first story, from its heading to the next of its level or
        above, with the paths of the examples it holds (examples, by the table's heading words)."""
        block = self._block_above(first_story, EXAMPLES)
        if block is None:
            return []
        level = self._level_at(block.start)
        under = [each for each in self._headings if block.start < each.at < block.end and each.level == level + 1]
        stop = next((each.at for each in under if OTHER_THAN_TABLE.match(each.words)), block.end)
        tables = []
        for heading in (each for each in under if each.at < stop):
            end = next((each.at for each in self._headings if each.at > heading.at and each.level <= heading.level), len(self._lines))
            tables.append(_Block(heading.at, min(end, stop), {f"{self._old_parent}/{tail}" for tail in examples.get(heading.words, [])}))
        return tables


def headings_in(lines: list[str]) -> list[Heading]:
    """Each heading of lines, a markdown file's, outside a fenced block."""
    found, fenced = [], False
    for at, line in enumerate(lines):
        if FENCE.match(line):
            fenced = not fenced
            continue
        heading = None if fenced else _HEADING.match(line)
        if heading:
            found.append(Heading(at, len(heading.group("marks")), heading.group("words")))
    return found


def front_matter_of(lines: list[str]) -> tuple[list[str], list[str]]:
    """The front matter lines, a markdown file's, open with, from its first ``---`` to its last, and the lines below it;
    no front matter when they open with none, or with one nothing closes."""
    if not lines or lines[0].strip() != "---":
        return [], lines
    end = next((at for at in range(1, len(lines)) if lines[at].strip() == "---"), None)
    return (lines[:end + 1], lines[end + 1:]) if end is not None else ([], lines)


def shifted(line: str, shift: int) -> str:
    """line, its heading marks moved shift levels, as deep as markdown goes; any other line as it is."""
    heading = _HEADING.match(line)
    if not shift or heading is None:
        return line
    marks = max(1, min(6, len(heading.group("marks")) + shift))
    return "#" * marks + line[len(heading.group("marks")):]


def _targets_of(text: str) -> set[str]:
    """Every link target text writes, but a link to an example by its path."""
    return {found.group("target") for found in _LINK_TARGET.finditer(text) if not found.group("target").startswith("#")}


def _example_paths_of(text: str) -> set[str]:
    return {found.group("path") for found in EXAMPLE_LINK.finditer(text)}
