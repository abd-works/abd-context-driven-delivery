"""The concept a class's member serves, as every format other than the class card writes it. A class card and a board's
card gather the members into one section for each concept under a `// Lines` line; a drawing and code keep properties
and operations apart, so each writes a `concept: Lines` comment above the first member of each concept in each part,
and each member after it serves that concept until the next one. Reading the comment back groups each member under its
class's concept of that name (``OoadClass.concept_named``), so the class card can be written again with one section for
each concept. A class whose members serve one concept, or none, writes no concept at all: one heading over every member
tells a reader nothing."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Iterable, List, Optional, Sequence, Tuple, TypeVar

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.concept import Concept

CONCEPT = "concept:"

Member = TypeVar("Member")


def serves_several_concepts(members: Iterable[object]) -> bool:
    """Whether members, every member of one class, serve more than one concept, so the class writes its concepts."""
    return len({id(member.concept) for member in members if member.concept is not None}) > 1


def concept_order(members: Iterable[Member]) -> List[Optional[Concept]]:
    """The concepts members serve, in the order each first comes; members under no concept come first, as none."""
    return list(dict.fromkeys(sorted((member.concept for member in members), key=lambda concept: concept is not None)))


class ConceptComments:
    """The `concept:` comments one class writes, each in its format's way (comment): above the first member of each
    concept, and none at all when the class's members (every member of it) serve one concept."""

    def __init__(self, comment: Callable[[str], str], every_member: Iterable[object]) -> None:
        self._comment = comment
        self.shown = serves_several_concepts(every_member)

    def above(self, concept: Optional[Concept]) -> List[str]:
        """The comment naming concept, as its first member is written; for a member that serves none after one that
        serves a concept, a `concept:` comment naming none, which ends the concept above it as an empty `//` line does
        on a class card; none when the class writes no concepts."""
        if not self.shown:
            return []
        return [self._comment(CONCEPT if concept is None else f"{CONCEPT} {concept.name}")]

    def lines(self, members: Iterable[Member], line_of: Callable[[Member], Sequence[str]]) -> List[str]:
        """Each of members' lines, with the comment naming its concept above the first member of each concept, and one
        naming none above a member that serves none after one that serves a concept."""
        lines: List[str] = []
        current = None
        for member in members:
            if member.concept is not current:
                lines.extend(self.above(member.concept))
            current = member.concept
            lines.extend(line_of(member))
        return lines


def concept_in(comment_text: str) -> Optional[str]:
    """The name of the concept a comment names, its comment mark already taken off; none for a comment that names no
    concept."""
    text = comment_text.strip()
    return text[len(CONCEPT):].strip() if text.startswith(CONCEPT) else None


def concept_above(lines: Sequence[str], line: Optional[int], comment_mark: str) -> Optional[str]:
    """The name of the concept a comment names in the run of comments, decorators, doc-comment lines and blank lines
    right above the declaration on line (counted from 1) of lines; none when no comment there names one. A blank line
    under a heading comment is ordinary layout, so a `concept:` comment set apart from its member by one still heads
    it; the run ends at the first line of code."""
    at = (line or 1) - 2
    while at >= 0:
        text = lines[at].strip()
        if text.startswith(comment_mark):
            named = concept_in(text[len(comment_mark):])
            if named is not None:
                return named
        elif text and not text.startswith(("@", "*", "/**", "*/")):
            return None
        at -= 1
    return None


def carried(named: Iterable[Tuple[Member, Optional[str]]]) -> List[Tuple[Member, str]]:
    """Each member with the name of the concept a comment above it names, else the one named for the member before it,
    since a format writes the comment above the first member of each concept only; members before any concept, and
    those under a comment that names none, carry none."""
    found: List[Tuple[Member, str]] = []
    current = ""
    for member, name in named:
        current = current if name is None else name
        found.append((member, current))
    return found


def gather_concepts(oclass: OoadClass, named: Iterable[Tuple[Member, Optional[str]]]) -> None:
    """Group each member under oclass's concept of the name it carries, made the first time a name comes; a member
    that carries no name serves no concept."""
    for member, name in named:
        if name:
            oclass.concept_named(name).group(member)


def with_concepts(lines: Iterable[str], comment_text: Callable[[str], Optional[str]]) -> List[Tuple[str, str]]:
    """Each line that is no concept comment, with the name of the concept the last comment above it named;
    comment_text gives a line's comment without its mark, or none for a line that is no comment."""
    found: List[Tuple[str, str]] = []
    current = ""
    for line in lines:
        said = comment_text(line)
        named = concept_in(said) if said is not None else None
        if named is not None:
            current = named
        else:
            found.append((current, line))
    return found
