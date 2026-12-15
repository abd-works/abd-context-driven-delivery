"""CodeLines. The lines a class is declared on in its code file, each edit of them written once and whole: a move that
took a member out in one write and put it in with the next lost the member when the second was refused (card
c482c64b2805)."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.graph.location import Location
from harness.graph.node_lines import NodeLines

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_class_model import CodeClass
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node


class CodeText:
    """The text of one code file, at file from the source root, as texts keep it, each write of which is refused when
    the file's language, as declared writes it, could not read what it leaves (*UnreadableSource*); while an edit is
    made of several writes (``as_one``) they are kept here, and written as one at its end."""

    def __init__(self, texts: "FileTexts", root: Path, file: str, declared: "CodeClass") -> None:
        self._texts = texts
        self._path = Path(root) / file
        self._file = file
        self._declared = declared
        # The lines the writes of the edit being made have left so far; none while none is.
        self._kept: list[str] | None = None

    def of(self, path: Path) -> list[str]:
        return self._texts.of(path) if self._kept is None else list(self._kept)

    def new_line(self, path: Path) -> str:
        return self._texts.new_line(path)

    def write(self, path: Path, lines: list[str]) -> None:
        if self._kept is not None:
            self._kept = list(lines)
            return
        self.refused_if_unreadable(lines)
        self._texts.write(path, lines)

    @contextmanager
    def as_one(self) -> Iterator[None]:
        """Every write made while the block runs written as one once it ends, and none of them when it fails."""
        self._kept = before = self._texts.of(self._path)
        try:
            yield
            lines = self._kept
        finally:
            self._kept = None
        if lines != before:
            self.write(self._path, lines)

    def refused_if_unreadable(self, lines: list[str]) -> None:
        held, left = ([line.rstrip("\r\n") for line in each] for each in (self._texts.of(self._path), lines))
        self._declared.refused_if_unreadable(self._file, held, left)


class CodeLines(NodeLines):
    """*CodeLines* are the lines of node in a code file, at place, which declared, the class as the file's language
    writes it, reads. An edit that would leave the file one the language cannot read is refused (*UnreadableSource*)
    before any line is written."""

    def __init__(self, node: "Node", texts: "FileTexts", place: Location, declared: "CodeClass") -> None:
        self._code = CodeText(texts, Path(node.practice.reading.in_graph.source_root), place.file, declared)
        super().__init__(node, self._code, place)

    def rendered_over(self, before: list[str], after: list[str]) -> bool:
        """As for any node, with every change of the edit in one write of the file."""
        if before == self.text:
            # Asked before the graph's nodes are moved by the changes, so a refused edit leaves them too as they were.
            self.refused_if_unreadable(after)
        with self._code.as_one():
            return super().rendered_over(before, after)

    def written_in_turn(self, *texts: list[str]) -> None:
        """Write each of texts over its own lines as the one before left them, in one write of the file, so a line moved
        is taken out, then put in, and the place of every node below either follows it."""
        self.refused_if_unreadable(texts[-1])
        with self._code.as_one():
            for text in texts:
                super().rendered_over(self.text, text)
                start, _ = self._span
                self._place = Location(self._file, start, start + len(text) - 1)

    def refused_if_unreadable(self, lines: list[str]) -> None:
        """Refuse lines in place of its own when its language could not read the file with them."""
        start, end = self._span
        held = self._stripped
        self._code.refused_if_unreadable([*held[:start - 1], *lines, *held[end:]])

    def file_without(self) -> list[str]:
        """The file's lines without its own, nor the blank lines that part them from the lines above when blank lines or
        the file's end follow them (``taken_out_apart``)."""
        start, end = self._span
        held = self._stripped
        if end == len(held) or not held[end].strip():
            while start > 1 and not held[start - 2].strip():
                start -= 1
        return [*held[:start - 1], *held[end:]]


class ClassDeclarationLines(CodeLines):
    """*ClassDeclarationLines* are the lines a class is declared on in its code file, as its language spans them, which
    a class added just after it is put in after."""

    def put_after(self, lines: list[str]) -> int:
        """Put lines, a new class's declaration, in just after these lines, every line after them moved down; answer
        the line the first of them that is not blank is on, where the new class begins."""
        end = self._span[1]
        self._replace(end + 1, end, lines)
        return end + 1 + next((index for index, line in enumerate(lines) if line.strip()), 0)
