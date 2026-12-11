"""StoryFolderMoved: the story files of one format moved from the folder under story_tests that an epic's old path names
to the folder its path names now, so the folder still gives each file its path (the graph-identity rule): a move of an
epic under another epic moves the story files under it, each format its own files."""

from __future__ import annotations

import os
import stat
from pathlib import Path

from harness.graph.file_lines import long_path


class StoryFileInTheWay(FileExistsError):
    """A story file is already at the place a move would put another, with other text: moving over it would lose it."""

    def __init__(self, moved: Path, there: Path) -> None:
        super().__init__(f"{there} already holds other text than {moved}, which the move would put there")
        self.moved = moved
        self.there = there


class StoryFolderMoved:
    """The files ending with suffix under the folder of story_tests an epic's or story's old path names, each moved to
    the same place under the folder its path names now, and every folder the move emptied taken away, up to
    story_tests."""

    def __init__(self, story_tests: Path, old_path: str, new_path: str, suffix: str) -> None:
        self._story_tests = story_tests
        self._old = story_tests / old_path
        self._new = story_tests / new_path
        self._suffix = suffix

    def moved(self) -> list[Path]:
        """Move each file, and answer each file's old and new place, so the graph reads both again: none when old holds
        no such file, as once the move was already made. A file already at its new place with the same text is left
        there and its copy at the old place taken away; one with other text is refused (*StoryFileInTheWay*) before any
        file moves."""
        if self._old == self._new or not long_path(self._old).is_dir():
            return []
        pairs = [(file, self._new / file.relative_to(self._old)) for file in self._files()]
        for file, there in pairs:
            if long_path(there).is_file() and long_path(there).read_bytes() != long_path(file).read_bytes():
                raise StoryFileInTheWay(file, there)
        for file, there in pairs:
            self._move(file, there)
        self._emptied_folders_taken_away()
        return [place for pair in pairs for place in pair]

    def _files(self) -> list[Path]:
        return sorted(file for file in Path(long_path(self._old)).rglob(f"*{self._suffix}") if file.is_file())

    def _move(self, file: Path, there: Path) -> None:
        long_path(there.parent).mkdir(parents=True, exist_ok=True)
        if long_path(there).is_file():
            long_path(file).unlink()
        else:
            os.replace(long_path(file), long_path(there))

    def _emptied_folders_taken_away(self) -> None:
        """Take away each folder under the old one that holds nothing now, the deepest first, then the old folder and
        each folder above it up to story_tests while it holds nothing."""
        under = sorted((each for each in Path(long_path(self._old)).rglob("*") if each.is_dir()), key=lambda each: len(each.parts), reverse=True)
        for folder in under:
            self._taken_away_when_empty(folder)
        folder = self._old
        while folder != self._story_tests and self._story_tests in folder.parents and self._taken_away_when_empty(Path(long_path(folder))):
            folder = folder.parent

    def _taken_away_when_empty(self, folder: Path) -> bool:
        """Take folder away when it holds nothing; whether it did. Windows marks a folder of the checkout read-only,
        which refuses its removal, so the mark is cleared first."""
        if not folder.is_dir() or any(folder.iterdir()):
            return False
        os.chmod(folder, stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
        folder.rmdir()
        return True
