"""StoryFilesBehind. The scenarios files and story tests each story of the map may be written in, found by its path."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.story_folders import StoryFolders
from cdd_guidance.practices.stories.model.story_map_files import STORY_FILE_SUFFIXES, is_story_map_file, may_hold_scenarios

if TYPE_CHECKING:
    from harness.graph.change_log import FormerPaths
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.graph_reading import StoriesReading


class StoryFilesBehind:
    """One look at the files the stories of stories are written in, for a caller that asks it of several, such as a
    drawing of the map: each folder is listed once, whichever of its stories asks (*StoryFolders*)."""

    def __init__(self, stories: StoriesReading) -> None:
        self._stories = stories
        # The folders of the stories each story map writes, by the folder the map sits in.
        self._folders: dict[Path, StoryFolders] = {}

    def of(self, story: Node) -> list[Path]:
        """The files Stories reads stories from in the folders story's path names, and in those of each path it held
        before a rename or a move the change log keeps, which leaves its files where they are
        (``ChangeLog.former_paths``)."""
        map_folder, path = self._stories.map_folder(story), story.path
        if map_folder not in self._folders:
            self._folders[map_folder] = StoryFolders(map_folder)
        held = (path, *self._former_paths.of(path))
        found = dict.fromkeys(file for each in held for file in self._folders[map_folder].files_of(each))
        return [file for file in found if self._writes_stories(file)]

    def scenarios_files_not_read(self, story: Node) -> list[Path]:
        """The markdown scenarios files story may be written in (``of``) that the graph has not read yet, found by listing
        its folders and reading none of them: a graph opened by names reads them only once the story or its sub-epic is
        opened, so until then what the graph holds names none of them (card 9b39e3b56078). A file of the sub-epic's own
        folder may write any story under it, so it is named for each of them until it is read."""
        reads = self._stories.graph.reads
        return [file for file in self.of(story) if _is_scenarios_file(file) and not reads.has_read(file)]

    def _writes_stories(self, path: Path) -> bool:
        """Whether the file at path is a scenarios file or a story test in a code format the practice reads."""
        if path.name.endswith(STORY_FILE_SUFFIXES) or may_hold_scenarios(path):
            return True
        return any(reader.is_story_file(path.as_posix()) for reader in self._code_readers)

    @cached_property
    def _former_paths(self) -> FormerPaths:
        """The paths the change log says the stories held before, read once for the whole look."""
        return self._stories.graph.changes.former_paths_now(self._stories.practice.key)

    @cached_property
    def _code_readers(self) -> list:
        return self._stories.practice.story_files(self._stories.root).code_readers


def _is_scenarios_file(path: Path) -> bool:
    """Whether the file at path is a markdown scenarios file: written in markdown, and no story map."""
    return path.suffix.lower() == ".md" and not is_story_map_file(path.as_posix())
