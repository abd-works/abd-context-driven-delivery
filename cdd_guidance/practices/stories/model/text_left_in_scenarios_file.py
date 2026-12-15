"""TextLeftInScenariosFile: what a scenarios file still writes once a move of a story's scenarios left it heading no
story, joined to the scenarios file they moved into (card b49f00b5b0f2). The sections moved took with them what they
link; a note on the sub-epic, a domain term or an Examples table no story links is the person's text all the same, and
went with the file when the file was taken away."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from functools import cached_property
from typing import Iterator

from cdd_guidance.practices.stories.model.scenarios_file_joined import STORY_OR_SCENARIO
from cdd_guidance.practices.stories.model.story_section_moved import BACKGROUND, BULLET, DOMAIN_TERMS, EXAMPLES, FENCE, OTHER_THAN_TABLE, STORY_LEVEL, front_matter_of, headings_in

# The heading of the sub-epic or epic a scenarios file writes its stories under: each file of one folder writes its own.
_TITLE = re.compile(r"^(sub-)?epic\s*[:\-]", re.IGNORECASE)
# A term as a Domain terms bullet names it, ``++term++`` or ``++[Term](link)++``.
_TERM = re.compile(r"\+\+\[?(?P<name>.+?)\]?(\([^)]*\))?\+\+")
# The most characters of a text the answer quotes: enough for the person to find it in the file.
_QUOTED = 100


class _Section:
    """A heading of a scenarios file with the lines written under it, up to the next heading of any level, and the
    sections under it; the file itself when its level is 0. ``key`` is what the same section of another file answers to:
    its words in any case, and nothing for the file or the heading of its sub-epic."""

    def __init__(self, level: int = 0, words: str = "", heading: str = "", own: list[str] | None = None, is_new: bool = False) -> None:
        self.level = level
        self.words = words
        self.heading = heading
        self.own = own or []
        self.is_new = is_new
        self.under: list[_Section] = []
        self.key = "" if _TITLE.match(words) else words.lower()
        # What the file itself wrote here, read before any text of the other file is put in.
        self._terms_written = {name for block in self.blocks if (name := _term_of(block))}
        self._writes_table = any(_is_table(block) for block in self.blocks)

    @property
    def blocks(self) -> list[list[str]]:
        """Each paragraph, table, fenced block and bullet, with the lines it carries on, the section writes itself."""
        blocks: list[list[str]] = [[]]
        fenced = False
        for line in self.own:
            fence = bool(FENCE.match(line))
            if not fenced and (not line.strip() or (BULLET.match(line) and not line[:1].isspace())):
                blocks.append([])
            if fenced or line.strip():
                blocks[-1].append(line)
            fenced = fenced != fence
        return [block for block in blocks if any(re.search(r"\w", line) for line in block)]

    def every(self) -> Iterator[_Section]:
        yield self
        for section in self.under:
            yield from section.every()

    def says_otherwise(self, block: list[str]) -> bool:
        """Whether the file already wrote here what block cannot stand beside: the same term in other words, or a table,
        whose examples a second table under one heading would be read with."""
        return _term_of(block) in self._terms_written or (self._writes_table and _is_table(block))

    def take(self, block: list[str]) -> None:
        """Put block after what the section writes, a blank line before it unless it follows a bullet as another."""
        follows = bool(BULLET.match(block[0])) and bool(self.blocks) and bool(BULLET.match(self.blocks[-1][0]))
        while self.own and not self.own[-1].strip():
            self.own.pop()
        if not follows and (self.own or self.heading):
            self.own.append("\n")
        self.own.extend([*block, "\n"])

    def new_under(self, words: str, level: int) -> _Section:
        """A section of words put last under this one, at level; an examples table above a Background or the domain
        terms an Examples heading holds, which end its tables."""
        at = next((at for at, each in enumerate(self.under) if EXAMPLES.match(self.words) and OTHER_THAN_TABLE.match(each.words)), len(self.under))
        section = _Section(level, words, f"{'#' * level} {words}\n", is_new=True)
        self.under.insert(at, section)
        return section

    def lines(self) -> list[str]:
        written = [*([self.heading] if self.heading else []), *self.own]
        for section in self.under:
            if section.is_new and written and written[-1].strip():
                written.append("\n")
            written.extend(section.lines())
        return written


class TextLeftInScenariosFile:
    """The text of left, a scenarios file heading no story now, that into, the scenarios file of the same folder its
    stories moved into, does not write yet: each put above into's first story, under the heading it stood under in left
    (``joined``). Text that would say something new of the stories into already held, a Background, or that into says
    otherwise, the same term, table or front matter, has no place there and is named (``with_no_place``), as each text
    put in is (``put_in``)."""

    def __init__(self, left: str, into: str) -> None:
        self._into = into.splitlines(keepends=True)
        self._front, lines = front_matter_of(self._into)
        self._head = _sections_of(lines[:_first_story(lines)])
        self._stories = lines[_first_story(lines):]
        self._held = {(section.key, _said(block)) for section in _sections_of(lines).every() for block in section.blocks}
        self.with_no_place: list[str] = []
        self.put_in: list[str] = []
        left_front, left_lines = front_matter_of(left.splitlines(keepends=True))
        self._take_front_matter(left_front)
        for path, block in self._left_blocks(_sections_of(left_lines), ()):
            self._take(path, block)

    @property
    def joined(self) -> str:
        """into, with each text of left that has a place in it."""
        return "".join(self._joined_lines)

    @cached_property
    def changes(self) -> list[tuple[int, int, list[str]]]:
        """Each run of into's lines, from start to end, 0-based and end excluded, that other lines take the place of,
        the last in the file first, so each is written without moving the lines of those before it."""
        stories = len(self._into) - len(self._stories)
        joined = self._joined_lines
        before, after = self._into[:stories], joined[:len(joined) - len(self._stories)]
        runs = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
        return [(start, end, after[first:last]) for kind, start, end, first, last in reversed(runs) if kind != "equal"]

    @property
    def _joined_lines(self) -> list[str]:
        ending = "\r\n" if self._into and self._into[0].endswith("\r\n") else "\n"
        below = [*self._head.lines(), *self._stories[:1]]
        gap = ["\n"] if self._front and below and below[0].strip() else []
        head = [line.rstrip("\r\n") + ending for line in [*self._front, *gap, *self._head.lines()]]
        if head and head[-1].strip() and self._stories:
            head.append(ending)
        return [*head, *self._stories]

    def _left_blocks(self, section: _Section, path: tuple[str, ...]) -> Iterator[tuple[tuple[str, ...], list[str]]]:
        """Each block of section and those under it, with the words of the headings it stands under, but the sub-epic's;
        a Background and the domain terms stand for themselves wherever they are written."""
        if section.key:
            path = (section.words,) if OTHER_THAN_TABLE.match(section.words) else (*path, section.words)
        for block in section.blocks:
            yield path, block
        for each in section.under:
            yield from self._left_blocks(each, path)

    def _take_front_matter(self, front: list[str]) -> None:
        lacked = [line for line in front if line.strip() and _said([line]) not in {_said([held]) for held in self._front}]
        if lacked and self._front:
            self.with_no_place.append(_named("front matter", lacked))
        elif lacked:
            self._front = front
            self.put_in.append(_named("front matter", lacked))

    def _take(self, path: tuple[str, ...], block: list[str]) -> None:
        """Put block, which left writes under the headings path, in into; name it when it has no place there."""
        if (path[-1].lower() if path else "", _said(block)) in self._held:
            return
        section, named = self._head_section(path), _named(path[-1] if path else "a note", block)
        if (path and BACKGROUND.match(path[0])) or (section is not None and section.says_otherwise(block)):
            self.with_no_place.append(named)
            return
        (section or self._new_section(path)).take(block)
        self.put_in.append(named)

    def _head_section(self, path: tuple[str, ...]) -> _Section | None:
        """The section above into's first story that path names; none when into writes none."""
        if not path:
            return self._top
        section = next((each for each in self._head.every() if each.key == path[0].lower()), None)
        for words in path[1:]:
            section = next((each for each in section.under if each.key == words.lower()), None) if section is not None else None
        return section

    def _new_section(self, path: tuple[str, ...]) -> _Section:
        """The section path names, made with each heading above it that into does not write yet."""
        above = self._head_section(path[:-1]) or self._new_section(path[:-1])
        level = above.level + 1 if above.level else self._story_level
        return above.new_under(path[-1], level)

    @property
    def _top(self) -> _Section:
        """The heading of the sub-epic above into's stories; the file itself when it writes none."""
        return next((each for each in self._head.every() if each.level and not each.key), self._head)

    @property
    def _story_level(self) -> int:
        return next((heading.level for heading in headings_in(self._stories)), STORY_LEVEL)


def _sections_of(lines: list[str]) -> _Section:
    """lines, a scenarios file without its front matter, as the sections its headings make."""
    headings = headings_in(lines)
    ends = [heading.at for heading in headings[1:]] + [len(lines)]
    file = _Section(own=lines[:headings[0].at if headings else len(lines)])
    open_sections = [file]
    for heading, end in zip(headings, ends):
        section = _Section(heading.level, heading.words, lines[heading.at], lines[heading.at + 1:end])
        while open_sections[-1].level >= heading.level:
            open_sections.pop()
        open_sections[-1].under.append(section)
        open_sections.append(section)
    return file


def _first_story(lines: list[str]) -> int:
    return next((heading.at for heading in headings_in(lines) if STORY_OR_SCENARIO.match(lines[heading.at])), len(lines))


def _is_table(block: list[str]) -> bool:
    return block[0].lstrip().startswith("|")


def _term_of(block: list[str]) -> str:
    """The domain term block, a bullet, names, in any case; empty for any other block."""
    term = _TERM.search(block[0]) if BULLET.match(block[0]) else None
    return term.group("name").lower() if term else ""


def _said(block: list[str]) -> str:
    return "\n".join(line.rstrip() for line in block)


def _named(heading: str, lines: list[str]) -> str:
    """What the answer calls a text with no place: the heading it stands under and the words it opens with."""
    words = " ".join(line.strip() for line in lines)
    return f'{heading}: "{words if len(words) <= _QUOTED else words[:_QUOTED].rstrip() + "…"}"'
