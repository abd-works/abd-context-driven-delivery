"""RenderedOver. A node's lines in its file written again from what its format's adapter renders of it before an edit and
after it: only the lines the edit changed in the render are written, each over the line of the file that writes it, so
the lines a person wrote in words of their own, which the adapter renders otherwise, stay as they were."""

from __future__ import annotations

from difflib import SequenceMatcher


class RenderedOver:
    """*RenderedOver* holds the node's lines as its format's adapter rendered them before an edit (``before``) and as
    the file holds them (``held``), and finds which line of the file each rendered line is: a line rendered as the file
    writes it, or a line in the same place of a stretch the file words otherwise, line for line. A rendered line the
    file never writes at all, such as a control's bound property a hand-written UX map leaves out, is unwritten."""

    def __init__(self, before: list[str], held: list[str]) -> None:
        self._before = before
        self._held = held
        self._at: dict[int, int] = {}
        self._unwritten: set[int] = set()
        for tag, start, end, held_start, held_end in SequenceMatcher(None, before, held, autojunk=False).get_opcodes():
            if tag == "equal" or (tag == "replace" and end - start == held_end - held_start):
                self._at.update({start + offset: held_start + offset for offset in range(end - start)})
            elif tag == "delete":
                self._unwritten.update(range(start, end))

    def changes(self, after: list[str]) -> list[tuple[int, int, list[str]]] | None:
        """Each change from before to after as the file's lines it is written over, from the last up, so writing each
        in turn leaves the lines of the file a change has not reached in their places: the first line, the line after
        the last, and the lines written there, counted from the node's first line; none when a changed line is written
        nowhere the render places it in the file, so nothing is written. Lines taken out may include lines the file never
        wrote (``_taken_out_span``)."""
        found = []
        changed = [opcode for opcode in SequenceMatcher(None, self._before, after, autojunk=False).get_opcodes() if opcode[0] != "equal"]
        for _tag, start, end, after_start, after_end in reversed(changed):
            if after_start == after_end and all(index in self._unwritten for index in range(start, end)):
                continue
            span = self._taken_out_span(start, end) if after_start == after_end else self._held_span(start, end)
            if span is None:
                return None
            found.append((span[0], span[1], after[after_start:after_end]))
        return found

    def _taken_out_span(self, start: int, end: int) -> tuple[int, int] | None:
        """The file's lines that write rendered lines start to end, which an edit takes out, leaving out the rendered
        lines the file never wrote; none when the rest are not written one after another in the file, or a line among
        them is worded otherwise in a stretch of another length."""
        found = [self._at.get(index) for index in range(start, end) if index not in self._unwritten]
        if None in found or found != list(range(found[0], found[0] + len(found))):
            return None
        return found[0], found[-1] + 1

    def _held_span(self, start: int, end: int) -> tuple[int, int] | None:
        """The file's lines that write rendered lines start to end, or where lines put in at start go; none when they
        are not written one after another in the file."""
        if start == end:
            return self._put_in_at(start)
        found = [self._at.get(index) for index in range(start, end)]
        if None in found or found != list(range(found[0], found[0] + len(found))):
            return None
        return found[0], found[-1] + 1

    def _put_in_at(self, start: int) -> tuple[int, int] | None:
        """Where lines rendered just before rendered line start go in the file: before the line that writes it, else
        after the line that writes the one above it, else at the top of an empty node."""
        if start in self._at:
            return self._at[start], self._at[start]
        if start - 1 in self._at:
            return self._at[start - 1] + 1, self._at[start - 1] + 1
        return (0, 0) if not self._before else None
