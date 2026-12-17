"""The lines a doc comment of Python code is written on, each within the width of a line of code: a description given on
one line, as a card's paragraph is, wrapped where it is too long, so a class or a member written by a node tool reads as
one written by hand (card 3558b4728417: ooad-class.new_class_after wrote BatchEdit's doc comment as one line)."""

from __future__ import annotations

import textwrap

LINE_WIDTH = 120
_QUOTES = '"""'


def doc_comment_lines(text: str, indent: str, width: int = LINE_WIDTH) -> list[str]:
    """text as a doc comment at indent, opened and closed by its quotes: each of its lines as it was where it fits within
    width, the quotes counted, else broken between words onto more lines at indent; a blank line kept blank."""
    said = text.split("\n")
    said[0] = f"{_QUOTES}{said[0]}"
    said[-1] = f"{said[-1]}{_QUOTES}"
    lines: list[str] = []
    for line in said:
        if not line.strip():
            lines.append("")
            continue
        lines.extend(textwrap.wrap(line, width, initial_indent=indent, subsequent_indent=indent, break_long_words=False, break_on_hyphens=False))
    return lines
