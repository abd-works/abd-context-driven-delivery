"""ScenarioMovedInCode. The block of a scenario a story test writes, with the code a person wrote in it, taken out of the
story it left and put in the one it moved to, in the same story test or another (card 9d08cfbe8d98)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
from typing import Callable, Mapping

from cdd_guidance.practices.source_code import relative_imports_moved
from cdd_guidance.practices.stories.model.declared_for_block import Declared, DeclaredForBlock
from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, StoryCall, every_call, story_calls
from cdd_guidance.practices.stories.model.story_test_blocks import depth_of, inside_long_texts
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft

# What a story with no scenario holds so it reads as code, and what a new story test says there.
_HOLDS_NONE = ("pass", "// TODO: add main-flow scenario")


@dataclass(frozen=True)
class ScenarioPlaces:
    """*ScenarioPlaces* is where the scenarios that move are written, each a story test, named from the source root, and
    the line its block opens on; the line the story they move to opens on in each story test that writes it; and the
    line of the first scenario of it that stands after them, in each story test that writes one."""

    moved: list[tuple[str, int]]
    story: Mapping[str, int] = field(default_factory=dict)
    following: Mapping[str, int] = field(default_factory=dict)


class ScenarioMovedInCode:
    """*ScenarioMovedInCode* is the move of each block of places in the story tests of one code format, each read as
    text_of gives it. made_new answers, for a story test whose kind none of those writing the story is, the one to make
    for the story, and its text with none of its scenarios."""

    def __init__(self, places: ScenarioPlaces, text_of: Callable[[str], str], made_new: Callable[[str], tuple[str, str]]) -> None:
        self._places = places
        self._text_of = text_of
        self._made_new = made_new
        self._tests: dict[str, _StoryTest] = {}
        self._stories = {file: self._test(file).line(line) for file, line in places.story.items()}
        self._following = {file: self._test(file).line(line) for file, line in places.following.items()}

    def written(self) -> dict[str, str]:
        """The text of each story test the move changes, by its file, every block moved. Refused (*StoryTestLeft*), no
        block moved, when one cannot move with all that its code uses, or would leave a file no longer reading as code."""
        blocks = [(file, self._test(file).line(line)) for file, line in sorted(self._places.moved)]
        taken_from: dict[str, str] = {}
        for file, opening in blocks:
            into = self._into(file)
            if taken_from.setdefault(into, file) != file:
                raise StoryTestLeft(f"writes the scenario too, and so does {taken_from[into]}, and the story it moved to has one story test for both: move it by hand, then call graph.synch", file=file)
            self._moved(file, opening, into)
        changed = {file: test.text for file, test in self._tests.items() if test.is_changed}
        self._refuse_lost(changed)
        return changed

    def _test(self, file: str) -> _StoryTest:
        if file not in self._tests:
            self._tests[file] = _StoryTest(file, self._text_of(file))
        return self._tests[file]

    def _into(self, file: str) -> str:
        """The story test the blocks of file go to: file itself where it writes the story too, else the one of its kind
        that does, else a new one."""
        if file in self._stories:
            return file
        held = next((each for each in self._stories if story_test_kind(each) == story_test_kind(file)), None)
        if held is not None:
            return held
        made, text = self._made_new(file)
        self._tests[made] = _StoryTest(made, text, is_new=True)
        self._stories[made] = self._tests[made].line(self._tests[made].first_story + 1)
        return made

    def _moved(self, file: str, opening: _Line, into: str) -> None:
        """Move the block that opens on the line opening of file into the story of into."""
        left, taking = self._test(file), self._test(into)
        story, call = left.story_around(opening)
        block = left.lines_of(call)
        text = "".join(block)
        is_its_own = left is taking and left.at(self._stories[into]) == left.line_at(story.start)
        if not is_its_own:
            name = left.declared.set_around(text, left.outside_scenarios(story))
            if name:
                raise StoryTestLeft(f"uses {name}, which its story sets outside its scenarios, and {into} does not: write that in the scenario, then call graph.synch", left.at(opening) + 1, opening.strip(), file)
        if left is not taking:
            taking.given([self._as_in(each, file, into) for each in left.declared.used_by(text)])
        apart = left.blank_lines_beside(block)
        left.taken_out(block, story_of=story)
        taking.put_in(block, self._stories[into], self._following.get(into), apart)

    @staticmethod
    def _as_in(declared: Declared, file: str, into: str) -> Declared:
        """declared, of file, as into writes it: a module imported by a relative path, reached from its folder."""
        if file.endswith(".py") or not declared.is_import:
            return declared
        folders = [each.rpartition("/")[0] for each in (file, into)]
        moved = relative_imports_moved(f"import x from {declared.module};", *folders, folders[0], folders[0])
        return replace(declared, module=moved[len("import x from "):-1])

    def _refuse_lost(self, changed: dict[str, str]) -> None:
        """Refuse the move when a story test it changes no longer reads as code, or a line a person wrote is in none."""
        for file, text in changed.items():
            try:
                story_calls(text, file.endswith(".py"))
            except CodeNotRead as unread:
                raise StoryTestLeft(f"the move would leave {file} no longer reading as code ({unread}), so each file is left as it was: move the scenario by hand, then call graph.synch") from unread
        said = lambda texts: Counter(line.strip() for text in texts for line in text.splitlines() if line.strip() and line.strip() not in _HOLDS_NONE)  # noqa: E731 - one count of lines
        lost = said([self._tests[file].read for file in changed]) - said(changed.values())
        if line := next((line for line in lost if not line.startswith(("import", "from", "} from"))), ""):
            raise StoryTestLeft(f"the move would lose `{line}`, so each file is left as it was: move the scenario by hand, then call graph.synch")


def story_test_kind(file: str) -> str:
    """What the name of file, a story test, says after the story or the sub-epic it is named by, which its folders name:
    ``_story.test.py``, ``_server_story.test.py`` or ``.story.domain.spec.py``. Two story tests of one story that run it
    against different tiers are of different kinds."""
    *folders, name = file.split("/")
    named = max((folder for folder in folders if name.replace("_", "-").startswith(folder) and name[len(folder):][:1] in ("_", ".")), key=len, default="")
    if named:
        return name[len(named):]
    at = name.find("_story.")
    return name[at:] if at >= 0 else name[name.find("."):]


class _Line(str):
    """One line of a story test, the same one wherever the lines around it move."""


class _StoryTest:
    """One story test as the move finds it (read) and changes it."""

    def __init__(self, file: str, text: str, is_new: bool = False) -> None:
        self.read = "" if is_new else text
        self._file = file
        self._is_python = file.endswith(".py")
        self._lines = [_Line(line) for line in text.splitlines(keepends=True)]
        self._ends = "\r\n" if "\r\n" in text else "\n"

    def _ended(self, line: str) -> _Line:
        """line, put in from elsewhere, ended as the file ends its lines."""
        return _Line(line.rstrip("\r\n") + self._ends)

    @property
    def text(self) -> str:
        return "".join(self._lines)

    @property
    def is_changed(self) -> bool:
        return self.text != self.read

    @property
    def declared(self) -> DeclaredForBlock:
        return DeclaredForBlock(self.text, self._is_python)

    @property
    def calls(self) -> list[StoryCall]:
        try:
            return story_calls(self.text, self._is_python)
        except CodeNotRead as unread:
            raise StoryTestLeft(f"it does not read as code ({unread}), so the scenario stays in it: mend it, then call graph.synch", file=self._file) from unread

    def line(self, number: int) -> _Line:
        return self._lines[number - 1]

    def at(self, line: _Line) -> int:
        return next(at for at, each in enumerate(self._lines) if each is line)

    def line_at(self, offset: int) -> int:
        return self.text.count("\n", 0, offset)

    @property
    def first_story(self) -> int:
        """The line, counted from 0, its first story opens on."""
        return min((self.line_at(call.start) for call in self.calls), default=len(self._lines))

    def story_around(self, opening: _Line) -> tuple[StoryCall, StoryCall]:
        """The story the scenario that opens on opening stands in, and the scenario."""
        at = self.at(opening)
        for story in every_call(self.calls):
            held = next((call for call in story.inside if call.verb == "scenario" and self.line_at(call.start) == at), None) if story.verb == "story" else None
            if held is not None:
                return story, held
        raise StoryTestLeft("stands in no story there, so it stays: move it by hand, then call graph.synch", at + 1, opening.strip(), self._file)

    def lines_of(self, call: StoryCall) -> list[_Line]:
        """The lines call is written on, with the comment lines just above it that stand as far in."""
        first, last = self.line_at(call.start), self.line_at(call.end - 1)
        depth, mark = depth_of(self._lines[first]), "#" if self._is_python else ("//", "/*", "*")
        while first and depth_of(self._lines[first - 1]) >= depth and self._lines[first - 1].strip().startswith(mark):
            first -= 1
        return self._lines[first:last + 1]

    def outside_scenarios(self, story: StoryCall) -> str:
        """The lines in story but those of its scenarios."""
        first, last = self.line_at(story.start) + 1, self.line_at(story.end - 1)
        inside = {id(line) for call in story.inside if call.verb == "scenario" for line in self.lines_of(call)}
        return "".join(line for line in self._lines[first:last + 1] if id(line) not in inside)

    def blank_lines_beside(self, block: list[_Line]) -> int:
        """How many blank lines part block from the scenario beside it, above it else below."""
        first, last = self.at(block[0]), self.at(block[-1])
        above = next((at for at in range(first - 1, -1, -1) if self._lines[at].strip()), -1)
        if above >= 0 and depth_of(self._lines[above]) >= depth_of(block[0]):
            return first - above - 1
        below = next((at for at in range(last + 1, len(self._lines)) if self._lines[at].strip()), len(self._lines))
        return below - last - 1 if below < len(self._lines) and depth_of(self._lines[below]) >= depth_of(block[0]) else (0 if self._is_python else 1)

    def given(self, declared: list[Declared]) -> None:
        """Declare each of declared above the first story and the comment that describes it, where the file does not."""
        head = self.first_story
        blank = next((at for at in range(head, 0, -1) if self._lines[at - 1].strip()), 0)
        if blank and self._lines[blank - 1].strip().endswith("*/"):
            head = blank
        while head and self._lines[head - 1].strip().startswith(("#", "*", "/*", "//")):
            head -= 1
        above = self.declared.head_given(declared, head, self._file)
        if above != "".join(self._lines[:head]):
            held = set(self._lines[:head])
            self._lines[:head] = [_Line(line) if line in held else self._ended(line) for line in above.splitlines(keepends=True)]

    def taken_out(self, block: list[_Line], story_of: StoryCall) -> None:
        """Take block out of its story, with the blank lines that parted it from the next scenario, or from the one above
        when it is the last; the story given what keeps it code when it holds nothing else."""
        first, last = self.at(block[0]), self.at(block[-1]) + 1
        opens, indent = self.line_at(story_of.start), block[0][:len(block[0]) - len(block[0].lstrip())]
        below = next((at for at in range(last, len(self._lines)) if self._lines[at].strip()), len(self._lines))
        if below < len(self._lines) and depth_of(self._lines[below]) >= depth_of(block[0]):
            last = below
        else:
            while first > opens + 1 and not self._lines[first - 1].strip():
                first -= 1
        held = any(line.strip() and not line.strip().startswith("#") for line in self.outside_scenarios(story_of).splitlines()) or sum(call.verb == "scenario" for call in story_of.inside) > 1
        self._lines[first:last] = [self._ended(f"{indent}pass")] if self._is_python and not held else []

    def put_in(self, block: list[_Line], story: _Line, following: _Line | None, apart: int) -> None:
        """Put block in the story that opens on story, apart blank lines from the scenarios beside it: just before the
        scenario that opens on following, else after the story's last, else in the place of what it holds for none."""
        call = next(call for call in every_call(self.calls) if call.verb == "story" and self.line_at(call.start) == self.at(story))
        scenarios = [each for each in call.inside if each.verb == "scenario"]
        blanks = [self._ended("") for _ in range(apart)]
        if following is not None:
            beside = self.lines_of(next(each for each in scenarios if self.line_at(each.start) == self.at(following)))
            at = self.at(beside[0])
            self._lines[at:at] = [*self._set_in(block, beside[0]), *blanks]
            return
        if scenarios:
            beside = self.lines_of(scenarios[-1])
            at = self.at(beside[-1]) + 1
            self._end_line(at - 1)
            self._lines[at:at] = [*blanks, *self._set_in(block, beside[0])]
            return
        first, last = self.at(story) + 1, self.line_at(call.end - 1)
        while not self._is_python and first <= last and self.line_at(call.inner[0]) >= first:
            first += 1
        body = range(first, last + (1 if self._is_python else 0))
        none = next((at for at in body if self._lines[at].strip() in _HOLDS_NONE), None)
        beside = next((self._lines[at] for at in body if self._lines[at].strip()), _Line(f"{story[:len(story) - len(story.lstrip())]}{'    ' if self._is_python else '  '}x"))
        at = none if none is not None else (last + 1 if self._is_python else last)
        self._end_line(at - 1)
        held = none is None and any(self._lines[each].strip() for each in body)
        self._lines[at:at + (none is not None)] = [*(blanks if held else []), *self._set_in(block, beside)]

    def _end_line(self, at: int) -> None:
        if not self._lines[at].endswith("\n"):
            self._lines[at:at + 1] = [self._ended(self._lines[at])]

    def _set_in(self, block: list[_Line], beside: str) -> list[_Line]:
        """block as far in as beside, a line of a text that goes on from the one above left as it is."""
        was, now = (line[:len(line) - len(line.lstrip())] for line in (block[0], beside))
        ended = [self._ended(line) for line in block]
        if was == now:
            return ended
        goes_on = inside_long_texts(list(block), "#" if self._is_python else "//")
        return [line if inside or not line.startswith(was) else _Line(f"{now}{line[len(was):]}") for line, inside in zip(ended, goes_on)]
