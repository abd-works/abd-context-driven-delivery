"""The lines a doc comment of Python code is written on, each within the width of a line of code: a description given on
one line, as a card's paragraph is, wrapped where it is too long, so a class or a member written by a node tool reads as
one written by hand (card 3558b4728417: ooad-class.new_class_after wrote BatchEdit's doc comment as one line)."""

from __future__ import annotations

from cdd_guidance.practices.clean_engineering.model.class_stereotypes import opens_a_part

LINE_WIDTH = 120
_QUOTES = '"""'
_FENCE = "```"


def doc_comment_lines(text: str, indent: str, width: int = LINE_WIDTH) -> list[str]:
    """text as a doc comment at indent, opened and closed by its quotes: each of its lines as it was where it fits within
    width, the quotes counted, else broken between words onto more lines at indent, never just before a word that would
    open a part of its own, such as a list marker, so the comment reads back as it was given (``paragraphs_joined``); a
    blank line kept blank, and a line set in from the margin or inside a fence of code, such as an example, kept whole
    as written (card 09de17709a21)."""
    said = text.split("\n")
    said[0] = f"{_QUOTES}{said[0]}"
    said[-1] = f"{said[-1]}{_QUOTES}"
    lines: list[str] = []
    fenced = False
    for line in said:
        is_fence = line.lstrip().removeprefix(_QUOTES).startswith(_FENCE)
        if not line.strip():
            lines.append("")
        elif fenced or is_fence or line[:1].isspace() or len(indent) + len(line.rstrip()) <= width:
            lines.append(f"{indent}{line.rstrip()}")
        else:
            lines.extend(_wrapped(line.split(), indent, width))
        fenced = fenced != is_fence
    return lines


def _wrapped(words: list[str], indent: str, width: int) -> list[str]:
    """words on lines at indent, as many on each as fit within width, a word longer than a line on one of its own; a line
    ends a word early rather than leave the next line opening a part of its own (``opens_a_part``)."""
    lines: list[str] = []
    start = 0
    while start < len(words):
        end, length = start + 1, len(indent) + len(words[start])
        while end < len(words) and length + 1 + len(words[end]) <= width:
            length += 1 + len(words[end])
            end += 1
        while start + 1 < end < len(words) and opens_a_part(" ".join(words[end:])):
            end -= 1
        lines.append(indent + " ".join(words[start:end]))
        start = end
    return lines
