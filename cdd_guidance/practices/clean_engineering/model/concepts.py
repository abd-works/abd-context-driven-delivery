"""The concept a class's member serves, as every format other than the class card writes it. A class card and a board's
card gather the members into one section for each concept under a `// Lines` line; a drawing and code keep properties
and operations apart, so each writes a `concept: Lines` comment above the first member of each concept in each part,
and each member after it serves that concept until the next one. Reading the comment back gives each member its
concept, so the class card can be written again with one section for each concept. A class whose members serve one
concept, or none, writes no concept at all: one heading over every member tells a reader nothing."""

from __future__ import annotations

from typing import Callable, Iterable, List, Optional, Sequence, Tuple, TypeVar

CONCEPT = "concept:"

Member = TypeVar("Member")


def serves_several_concepts(members: Iterable[object]) -> bool:
    """Whether members, every member of one class, serve more than one concept, so the class writes its concepts."""
    return len({getattr(member, "concept", "") for member in members} - {""}) > 1


def concept_order(members: Iterable[Member]) -> List[str]:
    """The concepts members serve, in the order each first comes; members under no concept come first, as ""."""
    return list(dict.fromkeys(sorted((getattr(member, "concept", "") for member in members), key=bool)))


class ConceptComments:
    """The `concept:` comments one class writes, each in its format's way (comment): above the first member of each
    concept, and none at all when the class's members (every member of it) serve one concept."""

    def __init__(self, comment: Callable[[str], str], every_member: Iterable[object]) -> None:
        self._comment = comment
        self.shown = serves_several_concepts(every_member)

    def above(self, concept: str) -> List[str]:
        """The comment naming concept, as its first member is written; none when the class writes no concepts."""
        return [self._comment(f"{CONCEPT} {concept}")] if self.shown and concept else []

    def lines(self, members: Iterable[Member], line_of: Callable[[Member], Sequence[str]]) -> List[str]:
        """Each of members' lines, with the comment naming its concept above the first member of each concept."""
        lines: List[str] = []
        current = ""
        for member in members:
            concept = getattr(member, "concept", "")
            if concept != current:
                lines.extend(self.above(concept))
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
