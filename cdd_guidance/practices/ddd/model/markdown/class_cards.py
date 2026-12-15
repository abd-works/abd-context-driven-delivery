"""Class cards under an aggregate — the model fidelity's `####` sections in the one class-card notation.

Each building block is a card (*DomainClass*); ``cards_of`` reads a `####` section into the cards it writes, and
*CardSection* reads each card's lines and writes a card back as its section. A card's members are read and written in Clean Engineering's class-card notation
(*ClassCard*), with DDD's own options: no constructor line, the stereotypes in their order, a repository drawn inside
its root's card, and the **Invariants** a card lists. A constructor a person wrote on a card is written back only on one
read for an edit of its document (``DomainClass.keeps_constructors``), so the edit changes its line too."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.markdown.class_card import OPERATIONS, PROPERTIES, REPOSITORY_IN_ROOT, ClassCard, lines_under, operation_line
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model import Operation

CARD = "#### "
# A building block's card writes no constructor line: its members start at the properties.
_MEMBERS = ClassCard([], writes_constructor=False)
# The same card for a block with no operations whose document writes no ``----`` above them, as the template writes a
# value object.
_MEMBERS_UNDIVIDED = ClassCard([], writes_constructor=False, divides_no_operations=False)


def cards_of(section: list[str]) -> list[DomainClass]:
    """The cards a `####` section writes: its own, from its heading, members and invariants, then the repository
    a `**Name** «Repository»` line below them writes inside it, with the members that follow that line."""
    cards = [DomainClass.from_heading(section[0].strip()[len(CARD):])]
    bodies: list[list[str]] = [[]]
    # Each line keeps how far it is set in: a note set in under a member is its own, while a `//` line at the start of
    # a line names the concept of the members below it.
    for line in (raw.rstrip() for raw in section[1:] if raw.strip()):
        in_root = REPOSITORY_IN_ROOT.match(line.strip())
        if in_root is None:
            bodies[-1].append(line)
            continue
        cards.append(_repository_in_root(in_root.group(1)))
        bodies.append([])
    for card, body in zip(cards, bodies):
        CardSection(card).read_body(body)
    return cards


def card_in_root(lines: list[str]) -> DomainClass | None:
    """The repository lines write inside their root's card, from its `**Name** «Repository»` line; none when the first
    line opens none."""
    opening = REPOSITORY_IN_ROOT.match(lines[0].strip())
    if opening is None:
        return None
    card = _repository_in_root(opening.group(1))
    CardSection(card).read_body([line.rstrip() for line in lines[1:] if line.strip()])
    return card


def _repository_in_root(name: str) -> DomainClass:
    """An empty card of the repository called name, written inside its root's."""
    card = DomainClass.from_heading(f"{name} <<Repository>>")
    card.written_in_root = True
    return card


class CardSection:
    """A building block's `####` section: its heading with its stereotypes, what it is in its own words under the
    heading (its intent), its members, and the invariants it lists;
    a repository drawn inside its root's card is a `**Name** «Repository»` line below the root's members."""

    def __init__(self, card: DomainClass) -> None:
        self._card = card

    def read_body(self, body: list[str]) -> None:
        """Read the card's lines in the class-card notation: its members, then the invariants its **Invariants**
        lists."""
        ClassCard(body, writes_constructor=False).read_into(self._card)
        self._card.divides_no_operations = any(line.strip() == OPERATIONS for line in body)
        head = body[: next((at for at, line in enumerate(body) if line.strip() == PROPERTIES), 0)]
        self._card.constructor_above = any(line.strip().lstrip("+- ").startswith(f"{each.name}(") for line in head for each in self._card.constructors)

    def lines(self) -> list[str]:
        card = self._card
        heading = f"**{card.name}** «Repository»" if card.written_in_root else f"{CARD}{card.heading}"
        members = _MEMBERS if card.divides_no_operations else _MEMBERS_UNDIVIDED
        about = [*card.intent.splitlines(), ""] if card.intent else []
        return [heading, "", *about, *self._with_constructors(members.lines_of(card, card.plain_properties)), ""]

    def _with_constructors(self, lines: list[str]) -> list[str]:
        """lines, those of the card's members, with each constructor the card keeps where a person wrote it: above the
        ``------``, or below the operation written before it."""
        card = self._card
        written = [each for each in card.constructors if card.keeps_constructors]
        for at, constructor in enumerate(written):
            own = _lines_of(constructor)
            if at == 0 and card.constructor_above:
                place, own = lines.index(PROPERTIES), [*own, ""]
            else:
                place = self._place_below(lines, constructor)
            lines = [*lines[:place], *own, *lines[place:]]
        return lines

    def _place_below(self, lines: list[str], constructor: Operation) -> int:
        """Where among lines constructor, one written among the card's operations, stands: below the operation before
        it, else first of them, else after every member."""
        before = self._card.operations[: self._card.operations.index(constructor)]
        for operation in reversed(before):
            above = _lines_of(operation)
            if above[0] in lines:
                return lines.index(above[0]) + len(above)
        return lines.index(OPERATIONS) + 1 if OPERATIONS in lines else len(lines)


def _lines_of(operation: Operation) -> list[str]:
    """operation's line on a card, with the calls and the invariants under it."""
    return [operation_line(operation), *lines_under(operation.callees, operation.invariant_lines())]
