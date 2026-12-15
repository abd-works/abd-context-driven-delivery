"""OwnStoryTest. The story test in one code format one story has for itself, in the story's own folder under
``story_tests`` (``{epic}/{sub-epic}/{story}/{story_snake}_story.test.py``): its text made from the story's scenarios,
and what a removal of it would lose."""

from __future__ import annotations

from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.code_story_map import CodeStoryMap
    from cdd_guidance.practices.stories.model.story_map import Story


class OwnStoryTest:
    """*OwnStoryTest* is the story test story has for itself as adapter, the story map of its code format, writes it.
    scenarios_file is the scenarios file the story was opened from, named from the source root, whose ``story_tests``
    the story test goes in; order is where the story comes on the story map (*StoryTree* ``order_of``)."""

    def __init__(self, adapter: type[CodeStoryMap], story: Story, scenarios_file: str, order: str) -> None:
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
        return model.writing.story_file(StoryFilePlace(story.parent, [story], epic_folder, f"{root}/{top}/examples", self._order), None)

    def steps_with_code(self, path: Path, text: str) -> list[str]:
        """What each step of text, the story test at path, says whose code someone wrote, which its removal loses."""
        model = self._adapter()
        stories = model.story_file(path.as_posix(), text).stories
        steps = [step for story in stories for holder in (*story.scenarios, *story.backgrounds) for first in holder.steps for step in (first, *first.ands)]
        # TypeScript and JavaScript mark a step nobody has written with a comment, which is read as its body.
        return [step.text for step in steps if not step.body.is_empty and step.body.text.strip() != model.writing.placeholder]

    def other_stories(self, path: Path, text: str) -> list[str]:
        """The name of each other story text, the story test at path, writes."""
        return [story.name for story in self._adapter().story_file(path.as_posix(), text).stories if story.name != self._story.name]
