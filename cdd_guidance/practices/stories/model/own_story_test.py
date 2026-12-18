"""OwnStoryTest. The story test in one code format one story has for itself, in the story's own folder under
``story_tests`` (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.py``): its text made from the story's scenarios,
and what a removal of it would lose."""

from __future__ import annotations

import re

from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.story_calls import CodeNotRead, every_call, lines_with_code, story_calls
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER
from cdd_guidance.practices.stories.model.story_test_kept import StoryTestKept
from cdd_guidance.practices.stories.model.story_test_left import StoryTestLeft
from cdd_guidance.practices.stories.model.story_test_library import LIBRARY_IMPORT

# The calls that hold steps, whose own lines a story test's removal gives up but whose other lines a person wrote.
_HOLDERS = ("story", "scenario", "background")
_COMMENT_OPENINGS = ("#", "//", "/*", "*")
# The import of the story test library in Python, which a story test made now writes too.
_PYTHON_LIBRARY_IMPORT = re.compile(r"^\s*from\s+story_test\s+import\b")

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.code_story_map import CodeStoryMap
    from cdd_guidance.practices.stories.model.story_map import Story


class OwnStoryTest:
    """*OwnStoryTest* is the story test story has for itself as adapter, the story map of its code format, writes it.
    scenarios_file is the scenarios file the story was opened from, named from root, the source root, whose
    ``story_tests`` the story test goes in; order is where the story comes on the story map (*StoryTree* ``order_of``)."""

    def __init__(self, adapter: type[CodeStoryMap], story: Story, root: Path, scenarios_file: str, order: str) -> None:
        self._root = root
        self._adapter = adapter
        self._story = story
        self._scenarios_file = scenarios_file
        self._order = order

    def written(self, left: set[str]) -> tuple[str, str]:
        """The file it is written in, named from the source root, and its text: each scenario of the story but those
        named in left, each step failing until its code is written."""
        # The writer imports the story map, whose own module imports this one.
        from cdd_guidance.practices.stories.model.story_writing import StoryFilePlace

        folders = PurePosixPath(self._scenarios_file).parts
        root = "/".join(folders[: folders.index(STORY_TESTS_FOLDER) + 1])
        model = self._adapter().copy_of(self._story.story_map)
        story = next(each for epic in model.descendants.epics() for each in epic.stories if each.read_path == self._story.read_path)
        story.scenarios = [scenario for scenario in story.scenarios if scenario.name not in left]
        epic_folder = f"{root}/{self._story.read_path.rpartition('/')[0]}"
        top = self._story.read_path.partition("/")[0]
        model.writing.import_library_of(self._root, f"{root}/{self._story.read_path}")
        return model.writing.story_file(StoryFilePlace(story.parent, [story], epic_folder, f"{root}/{top}/examples", self._order), None)

    def steps_with_code(self, path: Path, text: str) -> list[str]:
        """What each step of text, the story test at path, says whose code someone wrote, which its removal loses."""
        model = self._adapter()
        stories = model.story_file(path.as_posix(), text).stories
        steps = [step for story in stories for holder in (*story.scenarios, *story.backgrounds) for first in holder.steps for step in (first, *first.ands)]
        return [step.text for step in steps if not step.body.is_empty]

    def refuse_lines_lost(self, path: Path, text: str) -> None:
        """Refuse the removal of text, the story test at path (*StoryTestLeft*), when it holds a line a person wrote: one
        that is no call of a story, a scenario, a background or a step, nor a line the story test made now would hold, such
        as a helper, an import, what a person sets up outside the steps, a comment, or a test of their own."""
        lines, is_python = text.splitlines(), path.suffix == ".py"
        try:
            calls = [call for call in every_call(story_calls(text, is_python)) if call.verb in ("story", "scenario")]
        except CodeNotRead as unread:
            raise StoryTestLeft(f"it does not read as code, so what a person wrote in it is not known: {unread}") from unread
        made = {line.strip() for line in self.written(set())[1].splitlines()}
        opened = {text.count("\n", 0, call.start) for call in calls}
        written = set(lines_with_code(lines))
        given_up = [line for at, line in enumerate(lines) if at in opened or line.strip() in made or at not in written or LIBRARY_IMPORT.search(line)]
        StoryTestKept(lines, [], is_python).refuse_lost(given_up, [call.said or "" for call in calls if call.verb == "scenario"])

    def refuse_lines_outside_steps(self, path: Path, text: str) -> None:
        """Refuse the removal of text, the story test at path, with its story (*StoryTestLeft*), when it holds a line of
        code a person wrote outside the steps of its scenarios, such as a helper, an import or a set-up: a line no call of
        a story, a scenario, a background or a step opens or closes, and no step holds. The code of its steps goes with
        its scenarios, as a scenario's removal takes it, and so do its comments, such as those naming its epic, its
        story and its examples, which say nothing the story's removal leaves to keep."""
        lines = text.splitlines()
        try:
            calls = list(every_call(story_calls(text, path.suffix == ".py")))
        except CodeNotRead as unread:
            raise StoryTestLeft(f"it does not read as code, so what a person wrote in it is not known: {unread}") from unread
        line_of = lambda offset: text.count("\n", 0, offset)  # noqa: E731 - the line an offset of text stands on
        calls_written = {line_of(at) for call in calls for at in (call.start, max(call.start, call.end - 1))}
        in_steps = {at for call in calls if call.verb not in _HOLDERS for at in range(line_of(call.start), line_of(max(call.start, call.end - 1)) + 1)}
        for at in lines_with_code(lines):
            if at not in calls_written and at not in in_steps and not lines[at].lstrip().startswith(_COMMENT_OPENINGS) and not LIBRARY_IMPORT.search(lines[at]) and not _PYTHON_LIBRARY_IMPORT.match(lines[at]):
                raise StoryTestLeft("which no tool wrote and the removal would lose", at + 1, lines[at].strip())

    def other_stories(self, path: Path, text: str) -> list[str]:
        """The name of each other story text, the story test at path, writes."""
        return [story.name for story in self._adapter().story_file(path.as_posix(), text).stories if story.name != self._story.name]
