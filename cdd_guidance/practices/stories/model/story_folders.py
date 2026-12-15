"""StoryFolders. Where the scenarios and story tests of a project's stories sit on disk, told by each story's path alone."""

from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple

from harness.graph.skipped_folders import skips_folder
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER, StoryMapFiles


class _Listed(NamedTuple):
    """What one folder holds: the files in it, and the folders in it a scan of the working copy enters, by their whole
    paths."""

    files: list[str]
    folders: list[str]


class StoryFolders:
    """The folders ``story_tests/<epic>/<sub-epic>`` that mirror each story's place on the map, and each story's own folder
    below: every file a story is written in sits in one of the two, so its files are found by its path, before any of
    them is read. Stories of one sub-epic share its folder, and one file may write several of them. Each folder is listed
    once, the first time a story of it is asked for, so one is made for each look at the stories and kept no longer."""

    def __init__(self, root: Path) -> None:
        """The folders of the stories on the map the folder root holds."""
        folders = [folder.resolve() for folder in StoryMapFiles(root).story_folders()]
        self._tests = [str(folder if folder.name == STORY_TESTS_FOLDER else folder / STORY_TESTS_FOLDER) for folder in folders]
        self._listed: dict[str, _Listed] = {}

    def files_of(self, story_path: str) -> list[Path]:
        """Each file directly in the folder of the epic above the story at story_path, and each in the story's own folder
        or below it."""
        above = story_path.rpartition("/")[0]
        found: set[str] = set()
        for tests in self._tests:
            found.update(self._listing(os.path.normpath(os.path.join(tests, above))).files)
            found.update(self._files_below(os.path.normpath(os.path.join(tests, story_path))))
        return sorted(Path(file) for file in found)

    def files_of_epic(self, epic_path: str, held: set[str]) -> list[Path]:
        """Each file in the folder of the epic at epic_path, and in each folder below it that is no epic of held, the
        paths of the epics and sub-epics the graph holds, nor below one: the files of the stories directly under the
        epic, and of the sub-epics under it only story tests give."""
        found: list[str] = []
        for tests in self._tests:
            found += self._files_of_epic(os.path.normpath(os.path.join(tests, epic_path)), epic_path, held)
        return sorted(Path(file) for file in dict.fromkeys(found))

    def _files_of_epic(self, folder: str, path: str, held: set[str]) -> list[str]:
        listed = self._listing(folder)
        below = ((each, f"{path}/{os.path.basename(each)}") for each in listed.folders)
        return [*listed.files, *(file for each, under in below if under not in held for file in self._files_of_epic(each, under, held))]

    def _files_below(self, folder: str) -> list[str]:
        listed = self._listing(folder)
        return [*listed.files, *(file for below in listed.folders for file in self._files_below(below))]

    def _listing(self, folder: str) -> _Listed:
        """What folder holds; nothing for one that is not there."""
        if folder not in self._listed:
            listed = self._listed[folder] = _Listed([], [])
            try:
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if entry.is_file():
                            listed.files.append(entry.path)
                        elif entry.is_dir(follow_symlinks=False) and not skips_folder(entry.name):
                            listed.folders.append(entry.path)
            except OSError:
                pass
        return self._listed[folder]
