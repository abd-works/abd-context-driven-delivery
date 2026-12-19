"""NamedLines: the lines of a node's code files that write its name, in the shapes its practice declares it in or on
the lines the knowledge graph's edges to it say name it."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.file_texts import FileTexts

# Where a shape writes the node's name.
_NAME = "{name}"


class NamedLines:
    """The lines of files, in the text *FileTexts* keeps of each, that write a node's name: in one of the shapes its
    practice declares it in, such as a story test's `with story("Add Book"):` or a class's `class ChangeLog`, and on the
    lines another node's code names it, which the graph's edges to it keep (``named_on``), such as an import or a call.
    Renaming writes the new name there, every other character of every file as it was, so a rename changes only the
    lines that name the node."""

    def __init__(self, texts: FileTexts) -> None:
        self._texts = texts

    def renamed(self, files: list[Path], shapes: tuple[str, ...], old: str, new: str) -> bool:
        """Write new in place of old in each line of files that writes old in one of shapes; whether any line did, and so
        was written."""
        written = [self._written(file, lambda number, line: in_shapes_renamed(line, shapes, old, new)) for file in files]
        return any(written)

    def renamed_on(self, lines: dict[Path, set[int]], old: str, new: str) -> bool:
        """Write new in place of old, written whole, on each of the lines, counted from 1, of each file; whether any line
        did."""
        written = [self._written(file, lambda number, line, at=numbers: _whole(line, old, new) if number in at else line) for file, numbers in lines.items()]
        return any(written)

    def _written(self, file: Path, edit) -> bool:
        """Write file with edit made to each of its lines, given with its number; whether that changed any."""
        before = self._texts.of(file)
        after = [edit(number, line) for number, line in enumerate(before, 1)]
        if after == before:
            return False
        self._texts.write(file, after)
        return True


def in_shapes_renamed(line: str, shapes: tuple[str, ...], old: str, new: str) -> str:
    """line with each shape that writes old written with new instead."""
    for shape in shapes:
        before, after = shape.split(_NAME, 1)
        # A shape that writes nothing after the name ends where the name does, never inside a longer word.
        ending = re.escape(after) if after else r"(?![\w$])"
        line = re.sub(rf"{re.escape(before)}{re.escape(old)}{ending}", lambda _found: f"{before}{new}{after}", line)
    return line


def writes_a_shape(text: str, shapes: tuple[str, ...]) -> bool:
    """Whether a line of text starts, after its indent, with one of shapes writing any name: the place a code file
    holds a node of the kind that declares them, whatever it is called now, such as a story test's ``# Epic:`` line."""
    starts = "|".join(re.escape(shape.split(_NAME, 1)[0]) for shape in shapes)
    return bool(starts) and re.search(rf"^[ \t]*(?:{starts})\S", text, re.MULTILINE) is not None


def _whole(line: str, old: str, new: str) -> str:
    """line with each place it writes old whole, no other name running on from it, written with new."""
    return re.sub(rf"(?<![\w$]){re.escape(old)}(?![\w$])", lambda _found: new, line)
