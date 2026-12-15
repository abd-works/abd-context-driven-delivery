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


def _registers(node: ast.AST) -> bool:
    """Whether node calls ``shared_stories.scenario(...)``."""
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == _SCENARIO


def _quoted(name: str) -> str:
    """name as a Python string in double quotes."""
    return '"' + name.replace("\\", "\\\\").replace('"', '\\"') + '"'
