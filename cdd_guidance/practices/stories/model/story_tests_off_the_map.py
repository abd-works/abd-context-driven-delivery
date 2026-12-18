"""StoryTestsOffTheMap. The story tests in code under an epic's folder that hold a story the graph holds none of: a story
only story tests hold, which the story map has no story for. A graph opened by names reads the story map alone, so such
a story shows nowhere until its story test is read; opening the epic above it reads these (card 300fb6bcbc31)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.names_in_text import NameInText, names_found
from cdd_guidance.practices.stories.model.story_folders import StoryFolders
from cdd_guidance.practices.stories.model.story_map_files import story_paths_in

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading

_EPIC_TYPES = ("Epic", "SubEpic")


class StoryTestsOffTheMap:
    """One look at the story tests under the epics of one reading, for a view opening an epic."""

    def __init__(self, stories: StoriesReading) -> None:
        self._stories = stories
        in_graph = stories.in_graph
        self._held_epics = {node.path for kind in _EPIC_TYPES for node in in_graph.nodes(kind)}
        self._held_stories = {node.path for node in in_graph.nodes("Story")}

    def of(self, epic: Node) -> list[Path]:
        """The story tests in code in epic's folder, and in the folders below it that are no epic the graph holds, that
        hold a story at a path the graph holds no story at, each absolute."""
        files = StoryFolders(self._stories.map_folder(epic)).files_of_epic(epic.path, self._held_epics)
        return [file for file in files if self._holds_story_not_held(file)]

    def _holds_story_not_held(self, file: Path) -> bool:
        """Whether a story the text of file names sits at no path, of those its folders and its name give
        (``story_paths_in``), the graph holds a story at."""
        relative = file.relative_to(self._stories.root).as_posix() if file.is_relative_to(self._stories.root) else file.as_posix()
        return any(self._held_stories.isdisjoint(story_paths_in(relative, found.name)) for found in self._stories.names_in_text.of(file))


def story_names_in(reader, file: Path, text: str) -> list[NameInText]:
    """The story each story written in text, the text of the story test file reader reads, names, at the line that names
    it, read as a whole read reads the file (``story_file``): a browser story test names its stories by its
    ``test.describe(...)`` and a shared tier file by each ``@shared_stories.scenario("Story", ...)``, which the syntax of
    a story test alone found none of; none for a file no code reader reads."""
    if reader is None:
        return []
    names = list(dict.fromkeys(story.name for story in reader.story_file(file.as_posix(), text).stories if story.name))
    return names_found(sorted((name, max(text.find(name), 0), "Story") for name in names), text) if names else []
