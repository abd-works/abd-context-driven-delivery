"""NamedLines: the lines of a node's code files that write its name in the shapes its practice declares it in."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.file_texts import FileTexts

# Where a shape writes the node's name.
_NAME = "{name}"


class NamedLines:
    """The lines of files, in the text *FileTexts* keeps of each, that write a node's name in one of the shapes its
    practice declares it in, such as a story test's `with story("Add Book"):` and its `# Story: Add Book` comment.
    Renaming writes the new name in each such line, every other character of every file as it was, so a rename changes
    only the lines that name the node."""

    def __init__(self, texts: FileTexts, files: list[Path]) -> None:
        self._texts = texts
        self._files = files

    def renamed(self, shapes: tuple[str, ...], old: str, new: str) -> bool:
        """Write new in place of old in each line that writes old in one of shapes; whether any line did, and so was
        written."""
        written = False
        for file in self._files:
            lines = self._texts.of(file)
            renamed = [_renamed_line(line, shapes, old, new) for line in lines]
            if renamed != lines:
                self._texts.write(file, renamed)
                written = True
        return written


def _renamed_line(line: str, shapes: tuple[str, ...], old: str, new: str) -> str:
    """line with each shape that writes old written with new instead."""
    for shape in shapes:
        before, after = shape.split(_NAME, 1)
        # A shape that writes nothing after the name ends where the name does, never inside a longer word.
        ending = re.escape(after) if after else r"(?!\w)"
        line = re.sub(rf"{re.escape(before)}{re.escape(old)}{ending}", lambda _found: f"{before}{new}{after}", line)
    return line
