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
        for tag, start, end, held_start, held_end in _opcodes(before, held):
            if tag == "equal" or (tag == "replace" and end - start == held_end - held_start):
                self._at.update({start + offset: held_start + offset for offset in range(end - start)})
            elif tag == "delete":
                self._unwritten.update(range(start, end))

    def moved(self, after: list[str]) -> tuple[int, int, int] | None:
        """Where after is before with one stretch of its lines moved to another place among them, every line it moves
        and every line it passes as the file writes it: the first line of the stretch, the line after it and the line
        it goes before, counted from the node's first line, its blank lines at either end left out, which a render may
        write apart from the stretch, such as the blank line between two scenarios; none when after is not before so
        moved (``moved_before``)."""
        changed = [opcode for opcode in _opcodes(self._before, after, around=True) if opcode[0] != "equal"]
        if sorted(opcode[0] for opcode in changed) != ["delete", "insert"] or len(self._held) != len(self._before):
            return None
        taken = next(opcode for opcode in changed if opcode[0] == "delete")
        put = next(opcode for opcode in changed if opcode[0] == "insert")
        start, end = _without_blank_ends(self._before, taken[1], taken[2])
        if start == end or self._before[start:end] != [line for line in after[slice(*_without_blank_ends(after, put[3], put[4]))]]:
            return None
        target = put[1]
        first, last = min(start, target), max(end, target)
        if self._held[first:last] != self._before[first:last]:
            return None
        return start, end, target

    def moved_before(self, moved: tuple[int, int, int]) -> list[str]:
        """before with the stretch moved (``moved``) moved, as the file holds it once that move is written."""
        start, end, target = moved
        stretch, rest = self._before[start:end], self._before[:start] + self._before[end:]
        at = target if target < start else target - len(stretch)
        return rest[:at] + stretch + rest[at:]

    def changes(self, after: list[str]) -> list[tuple[int, int, list[str]]] | None:
        """Each change from before to after as the file's lines it is written over, from the last up, so writing each
        in turn leaves the lines of the file a change has not reached in their places: the first line, the line after
        the last, and the lines written there, counted from the node's first line; none when a changed line is written
        nowhere the render places it in the file, so nothing is written. A stretch the edit takes out or writes over may
        hold lines the file never wrote (``_held_span``)."""
        found = []
        changed = [opcode for opcode in _opcodes(self._before, after) if opcode[0] != "equal"]
        for _tag, start, end, after_start, after_end in reversed(changed):
            written = after[after_start:after_end]
            if not written and all(index in self._unwritten for index in range(start, end)):
                continue
            span = self._held_span(start, end)
            if span is None and start == end:
                span, written = self._put_in_after_unwritten(start, written)
            if span is None:
                return None
            found.append((span[0], span[1], written))
        return found

    def _put_in_after_unwritten(self, start: int, written: list[str]) -> tuple[tuple[int, int] | None, list[str]]:
        """Where lines rendered just before rendered line start go when blank lines the file never wrote come between
        them and the last line above that the file writes, such as the blank lines a render ends a card with: just after
        that line, with those blank lines written first, as the render parts them; nowhere when a line among them is not
        blank, or the file writes no line above."""
        above = start
        while above - 1 in self._unwritten:
            above -= 1
        between = self._before[above:start]
        if above - 1 not in self._at or any(line.strip() for line in between):
            return None, written
        at = self._at[above - 1] + 1
        return (at, at), [*between, *written]

    def _held_span(self, start: int, end: int) -> tuple[int, int] | None:
        """The file's lines that write rendered lines start to end, leaving out the rendered lines the file never wrote,
        or where lines put in at start go; none when the file writes none of them, they are not written one after
        another in the file, or a line among them is worded otherwise in a stretch of another length."""
        if start == end:
            return self._put_in_at(start)
        found = [self._at.get(index) for index in range(start, end) if index not in self._unwritten]
        if not found or None in found or found != list(range(found[0], found[0] + len(found))):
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


def _opcodes(first: list[str], second: list[str], around: bool = False) -> list[tuple[str, int, int, int, int]]:
    """How second differs from first, as ``SequenceMatcher.get_opcodes`` gives it, compared only over the lines between
    those both start and end with, and, around, as many lines again on each side: matching every line against every
    other took a minute on a node thousands of lines long, three times for one edit, while an edit changes a few lines
    among them (#205). A move asks for the lines around, which keep a stretch moved past another whole, though its last
    lines are worded as the other's are, such as two blocks both ending ``pass``: those lines are never more than the
    lines between. A change of lines asks for none, so a line changed among lines worded alike is found written over."""
    shortest = min(len(first), len(second))
    top = 0
    while top < shortest and first[top] == second[top]:
        top += 1
    bottom = 0
    while bottom < shortest - top and first[-1 - bottom] == second[-1 - bottom]:
        bottom += 1
    if around:
        between = max(len(first), len(second)) - top - bottom
        top, bottom = max(0, top - between), max(0, bottom - between)
    found = [("equal", 0, top, 0, top)] if top else []
    middle = SequenceMatcher(None, first[top:len(first) - bottom], second[top:len(second) - bottom], autojunk=False).get_opcodes()
    found += [(tag, start + top, end + top, second_start + top, second_end + top) for tag, start, end, second_start, second_end in middle]
    if bottom:
        found.append(("equal", len(first) - bottom, len(first), len(second) - bottom, len(second)))
    return _joined_equal(found)


def _joined_equal(opcodes: list[tuple[str, int, int, int, int]]) -> list[tuple[str, int, int, int, int]]:
    """opcodes with each two equal stretches that meet written as one, as ``SequenceMatcher`` writes them."""
    joined: list[tuple[str, int, int, int, int]] = []
    for opcode in opcodes:
        if joined and opcode[0] == "equal" and joined[-1][0] == "equal":
            joined[-1] = ("equal", joined[-1][1], opcode[2], joined[-1][3], opcode[4])
        else:
            joined.append(opcode)
    return joined


def _without_blank_ends(lines: list[str], start: int, end: int) -> tuple[int, int]:
    """Lines start to end of lines without the blank lines at either end."""
    while start < end and not lines[start].strip():
        start += 1
    while end > start and not lines[end - 1].strip():
        end -= 1
    return start, end
