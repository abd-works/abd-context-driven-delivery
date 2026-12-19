"""LeftoverScenariosFiles. The scenarios files a removal of their epic or sub-epic leaves, and their folders."""

from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.markdown.scenario_file import heading_of
from cdd_guidance.practices.stories.model.markdown.scenario_parts import TreeHeading
from cdd_guidance.practices.stories.model.scenarios_file_joined import heads_no_story
from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER, is_story_map_file
from harness.graph.file_lines import long_path
from harness.graph.skipped_folders import scanned_files

if TYPE_CHECKING:
    from harness.graph.file_texts import FileTexts

_HELD_TYPES = ("Epic", "SubEpic", "Story")
# The lines of a scenarios file its ``# Sub-epic:`` or ``# Epic:`` heading is looked for in, under its front matter.
_TREE_HEADING_LINES = 20


class LeftoverScenariosFiles:
    """*LeftoverScenariosFiles* are the markdown scenarios files under the story map's ``story_tests`` that head an
    epic or sub-epic the story map no longer holds, by their ``# Sub-epic:`` or ``# Epic:`` heading, and no story or
    scenario: what a removal of that epic left. What such a file writes, its heading, domain terms, Examples and
    Backgrounds, is its epic's, so it goes with it; left, the file drew a sub-epic no map node stands behind, at a path
    no tool finds, and its folder stood in the way of an epic renamed to the name it had (issue 301).

    A file of a folder whose path the map holds an epic, sub-epic or story at is its own and is never read; a file with
    no such heading, or still heading a story, is kept."""

    def __init__(self, in_graph, texts: FileTexts) -> None:
        self._in_graph = in_graph
        self._texts = texts
        self._root = Path(in_graph.source_root)
        self._story_tests = self._root / STORY_TESTS_FOLDER

    def taken_away(self) -> list[Path]:
        """Take each leftover file off the disk, and each folder under ``story_tests`` it leaves holding nothing; the
        files taken away."""
        files = self.files()
        for file in files:
            self._texts.take_away(file)
        for folder in sorted({file.parent for file in files}, key=lambda folder: len(folder.parts), reverse=True):
            self._emptied_folders_taken_away(folder)
        return files

    def files(self) -> list[Path]:
        """Each leftover scenarios file, as a path under the practice's folder."""
        if not long_path(self._story_tests).is_dir():
            return []
        held = self._paths_held()
        return [file for file in scanned_files(self._story_tests, {".md"}) if self._folder_path(file) not in held and self._is_left_over(file, held)]

    def _paths_held(self) -> set[str]:
        """The path of each epic, sub-epic and story read from a story map."""
        return {node.path for kind in _HELD_TYPES for node in self._in_graph.nodes(kind) if node.source is not None and is_story_map_file(node.source.file or "")}

    def _folder_path(self, file: Path) -> str:
        """The path the folders file sits in under ``story_tests`` give."""
        return file.parent.relative_to(self._story_tests).as_posix()

    def _is_left_over(self, file: Path, held: set[str]) -> bool:
        """Whether file heads an epic or sub-epic the map holds none of, and no story or scenario."""
        text = "".join(self._texts.of(file))
        heading = self._tree_heading(file, text)
        return heading is not None and heading.path not in held and heads_no_story(text)

    def _tree_heading(self, file: Path, text: str) -> TreeHeading | None:
        """The ``# Sub-epic:`` or ``# Epic:`` heading near the top of file; none when it has none."""
        for number, line in enumerate(text.splitlines()[:_TREE_HEADING_LINES], start=1):
            kind, match = heading_of(line)
            if kind == "tree":
                return TreeHeading(match.group(2), number, file.relative_to(self._root).as_posix())
        return None

    def _emptied_folders_taken_away(self, folder: Path) -> None:
        """Take away folder and each above it, up to ``story_tests``, that holds nothing. Windows marks a folder of the
        checkout read-only, which refuses its removal, so the mark is cleared first."""
        while self._story_tests in folder.parents and long_path(folder).is_dir() and not any(long_path(folder).iterdir()):
            os.chmod(long_path(folder), stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
            long_path(folder).rmdir()
            folder = folder.parent
