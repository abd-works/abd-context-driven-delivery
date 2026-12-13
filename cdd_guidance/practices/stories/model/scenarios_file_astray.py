"""ScenariosFileAstray. A scenarios file that holds a story's scenarios in a folder the story's path on its story map
does not lead to, and the folder that path leads to: what a tool that names the story's scenarios by the map's path is
told when the map has moved the story's epic and its files stayed where they were."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath

from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER, story_path_in


@dataclass(frozen=True)
class ScenariosFileAstray:
    """file, named from the project, holds the scenarios of the story the map holds at story_path, in a folder that
    leads to old_path, the path of an epic the map does not hold there (empty for a file outside story_tests, whose
    folders lead to no path); folder is the folder under the same story_tests that the story's epic's path on the map
    leads to, where the knowledge graph reads the file as that story's."""

    file: str
    old_path: str
    folder: str

    @classmethod
    def of(cls, file: str, story_path: str) -> "ScenariosFileAstray":
        """The scenarios file file, holding the scenarios of the story the map holds at story_path."""
        epic_path, _, own = story_path.rpartition("/")
        folders = PurePosixPath(file.replace("\\", "/")).parent.parts
        if STORY_TESTS_FOLDER not in folders:
            return cls(file, "", f"{STORY_TESTS_FOLDER}/{epic_path}")
        top = len(folders) - folders[::-1].index(STORY_TESTS_FOLDER)
        old_path = story_path_in(file, own).rpartition("/")[0]
        return cls(file, old_path, "/".join([*folders[:top], epic_path]))

    @property
    def said(self) -> str:
        """What the tool is told of the file: where it is, where to move it, and the tool that moves the story files a
        move on the map left behind."""
        told = f"{self.file} holds the story's scenarios in a folder its path on the story map does not lead to: move it to {self.folder}/"
        if self.old_path:
            told += f" (epic.move_story_tests, given old_path '{self.old_path}', moves the story files a move on the map left there)"
        return told
