"""StoryFolder. Where a story's scenarios and story tests sit on disk, told by the story's path alone."""

from __future__ import annotations

import os
from pathlib import Path

from harness.graph.skipped_folders import skips_folder
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER, StoryMapFiles


class StoryFolder:
    """The folder ``story_tests/<epic>/<sub-epic>`` that mirrors a story's place on the map, and the story's own folder
    below it: every file a story is written in sits in one of the two, so its files are found by its path, before any of
    them is read. Stories of one sub-epic share its folder, and one file may write several of them."""

    def __init__(self, root: Path, story_path: str) -> None:
        """The folder of the story at story_path, on the map the project folder root holds."""
        self._root = root
        self._path = story_path

    def files(self) -> list[Path]:
        """Each file directly in the folder of the epic above the story, and each in the story's own folder or below it."""
        found: list[Path] = []
        for folder in StoryMapFiles(self._root).story_folders():
            folder = folder.resolve()
            tests = folder if folder.name == STORY_TESTS_FOLDER else folder / STORY_TESTS_FOLDER
            epic, own = (tests / self._path).parent, tests / self._path
            found += _files_in(epic)
            found += [Path(folder, name) for folder, folders, names in os.walk(own) if not _skipped(folders) for name in names]
        return sorted(set(found))


def _files_in(folder: Path) -> list[Path]:
    """The files directly in folder; none for a folder that is not there. One listing, no walk: a read of UX asks it for
    each story its links lead into."""
    try:
        return [Path(entry.path) for entry in os.scandir(folder) if entry.is_file()]
    except OSError:
        return []


def _skipped(folders: list[str]) -> bool:
    """Leave out of a walk each folder a scan of the working copy never enters; never stops the walk itself."""
    folders[:] = [name for name in folders if not skips_folder(name)]
    return False
