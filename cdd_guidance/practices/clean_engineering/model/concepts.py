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


def place_of(member: object) -> Tuple[Optional[Concept], bool]:
    """Where member sits among its class's groups: the concept it serves, and whether it stands outside every group."""
    return member.concept, member.outside_groups


def concept_sections(*parts: Sequence[Member]) -> List[Tuple[Optional[Concept], List[Member]]]:
    """The members of parts (a class's properties, then its operations) gathered into the sections a card writes, each
    with the concept its members serve: first the class's identity, under none; then one section for each concept in
    the order the class holds them, as its file first names each, so a concept of operations alone written above one
    that has a property stays above it; each followed by the members written outside every group after that concept's members
    in their part, under none, so they keep their place and never join the group above them. A member outside every
    group with no concept above it in its part stands before the concept below it there, as the members of a concept
    taken off do: after the concept the class holds before that one, or with the identity when it holds none before; one
    with no concept below it either follows the last."""
    sections: dict = {}
    concepts = sorted({id(member.concept): member.concept for part in parts for member in part if member.concept is not None}.values(), key=lambda concept: concept.sequential_order)
    for part in parts:
        below = next((member.concept for member in part if member.concept is not None), None)
        before = concepts[:concepts.index(below)] if below is not None else concepts
        above = before[-1] if before else None
        for member in part:
            above = member.concept or above
            after = member.outside_groups and above is not None
            sections.setdefault((above if after else member.concept, after), []).append(member)
    order = [(None, False), *((key, after) for key in concepts for after in (False, True))]
    return [(None if after else key, sections[(key, after)]) for key, after in order if (key, after) in sections]


class ConceptComments:
    """The `concept:` comments one class writes, each in its format's way (comment): above the first member of each
    concept, and none at all when the class's members (every member of it) serve one concept."""

    def __init__(self, comment: Callable[[str], str], every_member: Iterable[object]) -> None:
        self._comment = comment
        self.shown = serves_several_concepts(every_member)

    def above(self, concept: Optional[Concept]) -> List[str]:
        """The comment naming concept, as its first member is written; for a member written outside every group, a
        `concept:` comment naming none, which ends the concept above it as an empty `//` line does on a class card; none
        when the class writes no concepts."""
        if not self.shown:
            return []
        return [self._comment(CONCEPT if concept is None else f"{CONCEPT} {concept.name}")]

    def lines(self, members: Iterable[Member], line_of: Callable[[Member], Sequence[str]]) -> List[str]:
        """Each of members' lines, with the comment naming its concept above the first member of each concept, and one
        naming none above the first of the members written outside every group."""
        lines: List[str] = []
        current = (None, False)
        for member in members:
            if place_of(member) != current:
                lines.extend(self.above(member.concept))
            current = place_of(member)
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


def carried(named: Iterable[Tuple[Member, Optional[str]]]) -> List[Tuple[Member, Optional[str]]]:
    """Each member with the name of the concept a comment above it names, else the one named for the member before it,
    since a format writes the comment above the first member of each concept only; members before any concept carry
    none, and those under a comment that names none carry an empty name, as members written outside every group."""
    found: List[Tuple[Member, Optional[str]]] = []
    current = None
    for member, name in named:
        current = current if name is None else name
        found.append((member, current))
    return found


def gather_concepts(oclass: OoadClass, named: Iterable[Tuple[Member, Optional[str]]]) -> None:
    """Group each member under oclass's concept of the name it carries, made the first time a name comes; a member
    that carries no name serves no concept, and one that carries an empty name stands outside every group."""
    for member, name in named:
        if name:
            oclass.concept_named(name).group(member)
        elif name == "":
            member.outside_groups = True


def with_concepts(lines: Iterable[str], comment_text: Callable[[str], Optional[str]]) -> List[Tuple[Optional[str], str]]:
    """Each line that is no concept comment, with the name of the concept the last comment above it named: none before
    any, and an empty name under a comment that names none; comment_text gives a line's comment without its mark, or
    none for a line that is no comment."""
    found: List[Tuple[Optional[str], str]] = []
    current = None
    for line in lines:
        said = comment_text(line)
        named = concept_in(said) if said is not None else None
        if named is not None:
            current = named
        else:
            found.append((current, line))
    return found
