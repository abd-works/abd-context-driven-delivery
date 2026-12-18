"""SharedStoryMoved: one story's scenarios parted from a shared story file that holds its sub-epic's other stories too, so
a story moved under another epic takes them to a shared story file of its own."""

from __future__ import annotations

import ast
import re
from functools import cached_property

_SCENARIO = "scenario"
# The name a shared story file gives the stories it holds, as its folder's sub-epic or story is called.
_HELD_AS = re.compile(r"""(?P<lead>\bSharedStories\(\s*)(?P<quote>["'])(?P<name>(?:\\.|(?!(?P=quote))[^\\])*)(?P=quote)""")


class StoriesNotParted(ValueError):
    """A shared story file registers the scenarios of several stories in one statement, such as a loop over them, or the
    scenarios of a story it names only as it runs, so no line of it is one story's alone; nothing is written."""

    def __init__(self, story: str, line: int) -> None:
        super().__init__(f"line {line} registers scenarios of more stories than {story}, or of one it names only as it runs, so its scenarios cannot be parted from the others'")
        self.story, self.line = story, line


class SharedStoryMoved:
    """*SharedStoryMoved* is text, a shared story file, parted in two: ``taken``, the same file holding the scenarios of
    story alone, and ``left``, the file holding every other story's. What the file writes outside its scenarios, such as
    its imports and the helper functions their steps call, stays in both. Refused (*StoriesNotParted*) when the file
    registers scenarios of the story and of another in one statement."""

    def __init__(self, text: str, story: str) -> None:
        self._lines = text.splitlines(keepends=True)
        self._story = story

    @property
    def left(self) -> str:
        """The file without the scenarios of the story; empty when it holds no other story's."""
        return self._without(own=True) if any(not own for _, _, own in self._statements) else ""

    @property
    def taken(self) -> str:
        """The file with the scenarios of the story alone, the stories it holds called as the story is."""
        called = _quoted(self._story)
        return _HELD_AS.sub(lambda held: f"{held.group('lead')}{called}", self._without(own=False), count=1)

    def _without(self, own: bool) -> str:
        """The lines of the file but for the statements that register the scenarios of the story, or of every other
        story, each with the comment lines just above it and the blank lines that parted it from the rest."""
        kept = list(self._lines)
        for start, end, is_own in reversed(self._statements):
            if is_own is not own:
                continue
            while start > 1 and kept[start - 2].lstrip().startswith("#"):
                start -= 1
            while start > 1 and not kept[start - 2].strip():
                start -= 1
            del kept[start - 1:end]
        return "".join(kept)

    @cached_property
    def _statements(self) -> list[tuple[int, int, bool]]:
        """The first and last line of each statement of the file that registers scenarios, and whether they are the
        story's."""
        found = []
        for statement in ast.parse("".join(self._lines)).body:
            stories = [self._story_of(call) for call in ast.walk(statement) if _registers(call)]
            if not stories:
                continue
            start = min([statement.lineno, *(each.lineno for each in getattr(statement, "decorator_list", []))])
            if None in stories or (self._story in stories and len(set(stories)) > 1):
                raise StoriesNotParted(self._story, start)
            found.append((start, statement.end_lineno, stories[0] == self._story))
        return found

    @staticmethod
    def _story_of(call: ast.Call) -> str | None:
        """The story call registers a scenario of; none when the file does not write its name there."""
        named = call.args[0] if len(call.args) > 1 else None
        return named.value if isinstance(named, ast.Constant) else None


class SharedScenarioMoved:
    """*SharedScenarioMoved* is text, a shared story file, with one scenario registered under another story of its sub-epic: the call that registers it names that story, and its statement stands after that story's last scenario, or before the one it goes before; where the file registers nothing of that story, the statement stays where it stands (issue 281). A scenario moved to a story of another sub-epic is taken out of its file (``taken_out``) and put in the other's (``put_in``), the call naming its new story there."""

    def __init__(self, text: str) -> None:
        self.text = text

    def under(self, line: int, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with the scenario whose statement opens on line, counted from 1, registered under story, whose
        scenarios' statements open on story_lines, as the knowledge graph holds them: just before the statement that
        opens on before_line, else after story's last; where the file registers nothing of story, where it stands.
        Refused (*StoriesNotParted*) when no statement of one scenario opens on line."""
        lines = self.text.splitlines(keepends=True)
        registered = _Registered.every(self.text)
        moved = next((each for each in registered if each.start == line and each.scenario is not None), None)
        if moved is None:
            raise StoriesNotParted(story, line)
        lines[moved.named_on - 1] = moved.story_named(lines[moved.named_on - 1], story)
        others = [each for each in registered if each.start in story_lines and each is not moved]
        if others:
            following = next((each for each in others if each.start == before_line), None)
            self._put_beside(lines, moved, following or others[-1], following is not None)
        return "".join(lines)

    def taken_out(self, line: int) -> tuple[str, str]:
        """The text without the scenario whose statement opens on line, counted from 1, with its comments and the blank
        lines that parted it from the rest, and that statement with its comments: the scenario taken out of a shared
        story file to be put in another's (``put_in``). Refused (*StoriesNotParted*) when no statement of one scenario
        opens on line."""
        lines = self.text.splitlines(keepends=True)
        moved = next((each for each in _Registered.every(self.text) if each.start == line and each.scenario is not None), None)
        if moved is None:
            raise StoriesNotParted("", line)
        first = moved.first_line(lines)
        block = "".join(lines[first - 1:moved.end])
        while first > 1 and not lines[first - 2].strip():
            first -= 1
        del lines[first - 1:moved.end]
        return "".join(lines), block if block.endswith("\n") else f"{block}\n"

    def put_in(self, block: str, story: str, story_lines: list[int], before_line: int | None) -> str:
        """The text with block, a scenario's statement taken out of another shared story file (``taken_out``),
        registered under story, whose scenarios' statements open on story_lines here: just before the statement that
        opens on before_line, else after story's last, else last in the file."""
        text = self.text if not self.text or self.text.endswith("\n") else f"{self.text}\n"
        appended = f"{text}\n\n{block}"
        last = _Registered.every(appended)[-1]
        return SharedScenarioMoved(appended).under(last.start, story, story_lines, before_line)

    def _put_beside(self, lines: list[str], moved: _Registered, beside: _Registered, is_before: bool) -> None:
        """Take moved's statement, with its comments and the blank lines above them, out of lines, and put it two blank
        lines apart just before beside's, or just after it."""
        first = moved.first_line(lines)
        block = lines[first - 1:moved.end]
        block[-1] = block[-1] if block[-1].endswith("\n") else f"{block[-1]}\n"
        at = beside.first_line(lines) - 1 if is_before else beside.end
        while first > 1 and not lines[first - 2].strip():
            first -= 1
        del lines[first - 1:moved.end]
        at -= moved.end - first + 1 if at >= moved.end else 0
        if at == len(lines) and lines and not lines[-1].endswith("\n"):
            lines[-1] += "\n"
        lines[at:at] = [*block, "\n", "\n"] if is_before else ["\n", "\n", *block]


class _Registered:
    """One statement of a shared story file that registers a scenario: its first and last line, counted from 1, the
    story and scenario it names, none where it does not write a name there, and the line and offsets of the story's
    name."""

    def __init__(self, statement: ast.stmt, call: ast.Call) -> None:
        self.start = min([statement.lineno, *(each.lineno for each in getattr(statement, "decorator_list", []))])
        self.end = statement.end_lineno
        names = [arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else None for arg in call.args]
        self.story = names[0] if len(names) > 1 else None
        self.scenario = names[1] if len(names) > 1 else None
        self._named = call.args[0] if call.args else None
        self.named_on = self._named.lineno if self._named is not None else self.start

    @classmethod
    def every(cls, text: str) -> list[_Registered]:
        """Each statement of text that registers one scenario, in the order the file writes them."""
        found = []
        for statement in ast.parse(text).body:
            calls = [call for call in ast.walk(statement) if _registers(call)]
            if len(calls) == 1:
                found.append(cls(statement, calls[0]))
        return found

    def story_named(self, line: str, story: str) -> str:
        """line, the one the story's name is written on, naming story instead."""
        written = line.encode("utf-8")
        return (written[:self._named.col_offset] + _quoted(story).encode("utf-8") + written[self._named.end_col_offset:]).decode("utf-8")

    def first_line(self, lines: list[str]) -> int:
        """Its first line with the comment lines just above it, counted from 1."""
        first = self.start
        while first > 1 and lines[first - 2].lstrip().startswith("#"):
            first -= 1
        return first


def _registers(node: ast.AST) -> bool:
    """Whether node calls ``shared_stories.scenario(...)``."""
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == _SCENARIO


def _quoted(name: str) -> str:
    """name as a Python string in double quotes."""
    return '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'
