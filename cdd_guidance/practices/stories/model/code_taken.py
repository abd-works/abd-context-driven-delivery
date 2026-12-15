"""CodeTaken. The code people wrote that an edit takes out of story tests, which the edit's answer names, so a person can
put back what they still want."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from harness.graph.file_texts import FileChangedOutside

if TYPE_CHECKING:
    from pathlib import Path

    from cdd_guidance.practices.stories.model.story_map import StoryMap
    from harness.graph.file_texts import FileTexts


def code_told(held: list[tuple[str, list[tuple[int, str]]]]) -> list[str]:
    """Each file of held beside its lines, by their numbers there, as an answer says them."""
    return ["\n".join([file, *(f"{number}: {line.strip()}" for number, line in lines)]) for file, lines in held if lines]


class CodeTaken:
    """*CodeTaken* is losing, each story test under root beside the lines of code an edit would take out of it, by their
    numbers there, read in texts before the edit is made. Only a line the story test then says fewer times than before
    was taken: one the edit left is not told."""

    def __init__(self, texts: FileTexts, root: Path, losing: list[tuple[str, list[tuple[int, str]]]]) -> None:
        self._texts, self._root = texts, root
        self._losing = [(file, lines) for file, lines in losing if lines]
        self._before = {file: self._text_of(file) for file, _ in self._losing}

    def told_by(self, saved: StoryMap) -> StoryMap:
        """saved, the map the edit left, its answer saying what it took (``said``)."""
        return saved.opened.code_taken_told(self) if self._losing else saved

    @property
    def said(self) -> str:
        """Each story test that lost lines, with them, asked once the edit is written in every format: the story tests
        are written after the map is saved."""
        return "\n".join(code_told([(file, self._gone_of(file, lines)) for file, lines in self._losing]))

    def _gone_of(self, file: str, lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
        """Those of lines that file says fewer times now; none when it holds what it did, or a hand changed it since."""
        held, left = self._before[file], self._text_of(file)
        if left is None:
            return []
        before, now = (Counter(line.strip() for line in text or []) for text in (held, left))
        return [(number, line) for number, line in lines if now[line.strip()] < before[line.strip()]]

    def _text_of(self, file: str) -> list[str] | None:
        """The lines of the story test file as the graph holds them; none when a hand changed it since, so no edit wrote it."""
        try:
            return self._texts.of(self._root / file)
        except FileChangedOutside:
            return None
