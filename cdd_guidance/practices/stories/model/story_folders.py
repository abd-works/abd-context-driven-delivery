"""StoryFolders. Where the scenarios and story tests of a project's stories sit on disk, told by each story's path alone."""

from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple

from harness.graph.file_lines import kept_listing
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
    once, the first time a story of it is asked for, so one is made for each look at the stories and kept no longer; a
    listing is taken from the process's kept listings (``kept_listing``), listed again only once the folder's time
    changed, and a folder its parent's listing does not hold is not looked for at all. Each read of the story map makes
    one, and listing every story's folders afresh took 0.23 s of its 0.26 s on this repository, most of it looking for
    folders no story has, under the graph's turn, so 13 Story UI reads at once each waited 43 s (card d0a4d2f67de2)."""

    def __init__(self, root: Path) -> None:
        """The folders of the stories on the map the folder root holds."""
        folders = [folder.resolve() for folder in StoryMapFiles(root).story_folders()]
        self._tests = [os.path.normpath(folder if folder.name == STORY_TESTS_FOLDER else folder / STORY_TESTS_FOLDER) for folder in folders]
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
        """What folder holds; nothing for one that is not there, which is known from its parent's listing below a
        story tests folder, so it is never looked for."""
        if folder not in self._listed:
            self._listed[folder] = self._listed_now(folder)
        return self._listed[folder]

    def _listed_now(self, folder: str) -> _Listed:
        parent = os.path.dirname(folder)
        if folder not in self._tests and any(parent == tests or parent.startswith(tests + os.sep) for tests in self._tests):
            if folder not in self._listing(parent).folders:
                return _Listed([], [])
        listed = kept_listing(folder)
        if listed is None:
            return _Listed([], [])
        folders, names, _linked = listed
        return _Listed([os.path.join(folder, name) for name in names], [os.path.join(folder, name) for name in folders if not skips_folder(name)])
