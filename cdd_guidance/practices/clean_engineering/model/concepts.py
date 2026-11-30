"""The concept a class's member serves, as every format other than the class card writes it. A class card gathers its
members into one section for each concept under a `// Lines` line; a drawing, a board and code keep properties and
operations apart, so each writes a `concept: Lines` comment above the first member of each concept in each part, and
each member after it serves that concept until the next one. Reading the comment back gives each member its concept,
so the class card can be written again with one section for each concept."""

from __future__ import annotations

from typing import Callable, Iterable, List, Optional, Sequence, Tuple, TypeVar

CONCEPT = "concept:"

Member = TypeVar("Member")


def concept_lines(members: Iterable[Member], line_of: Callable[[Member], Sequence[str]], comment: Callable[[str], str]) -> List[str]:
    """Each member's lines, with a comment naming its concept above the first member of each concept; comment writes
    one in the format's own way."""
    lines: List[str] = []
    current = ""
    for member in members:
        concept = getattr(member, "concept", "")
        if concept and concept != current:
            lines.append(comment(f"{CONCEPT} {concept}"))
        current = concept
        lines.extend(line_of(member))
    return lines


def concept_named(comment_text: str) -> Optional[str]:
    """The concept a comment names, its comment mark already taken off; none for a comment that names no concept."""
    text = comment_text.strip()
    return text[len(CONCEPT):].strip() if text.startswith(CONCEPT) else None


def concept_above(lines: Sequence[str], line: Optional[int], comment_mark: str) -> Optional[str]:
    """The concept a comment names in the run of comments, decorators and doc-comment lines right above the declaration
    on line (counted from 1) of lines; none when no comment there names one."""
    at = (line or 1) - 2
    while at >= 0:
        text = lines[at].strip()
        if text.startswith(comment_mark):
            named = concept_named(text[len(comment_mark):])
            if named is not None:
                return named
        elif not text.startswith(("@", "*", "/**", "*/")):
            return None
        at -= 1
    return None


def carry_concepts(members: Iterable[object]) -> None:
    """Give each member with no concept of its own the concept of the member before it, since a format writes the
    comment above the first member of each concept only; members before any concept keep none."""
    current = ""
    for member in members:
        current = getattr(member, "concept", "") or current
        member.concept = current


def with_concepts(lines: Iterable[str], comment_text: Callable[[str], Optional[str]]) -> List[Tuple[str, str]]:
    """Each line that is no concept comment, with the concept the last comment above it named; comment_text gives a
    line's comment without its mark, or none for a line that is no comment."""
    found: List[Tuple[str, str]] = []
    current = ""
    for line in lines:
        said = comment_text(line)
        named = concept_named(said) if said is not None else None
        if named is not None:
            current = named
        else:
            found.append((current, line))
    return found
