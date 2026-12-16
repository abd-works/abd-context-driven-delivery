"""Where a markdown model document writes each class card: the heading that names the class, the lines up to the next
heading of its level or above, and the line under it that declares each member. A markdown class model reads a card's
text, not its lines, so a graph that holds a class read from a document places it here, and a reader of the graph opens
the card's lines in the document as it opens a class's lines in code."""

from __future__ import annotations

import json
import re
from functools import cached_property
from typing import TYPE_CHECKING, Iterable

from harness.guidance.link_target import LinkTarget

from cdd_guidance.practices.clean_engineering.model.class_stereotypes import without_marks

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, OoadClass

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
# The name a heading gives: its first word once its stereotypes and bold or code marks are gone.
_HEADING_NAME = re.compile(r"[A-Za-z_$][\w$]*")
# The start of a member line, up to the member's name: its visibility, its `{static}` mark and any stereotypes.
_MEMBER_START = re.compile(r"^\s*[+\-#~]\s*(?:\{\w+\}\s*)?(?:<<[^>]*>>\s*)*")
# The line above a card's members.
_SECTIONS = re.compile(r"-{6}\s*$")
# What follows the name of a property and of an operation on its member line.
_PROPERTY, _OPERATION = r"(?!\s*\()", r"\s*\("
# The end of a member's name, followed by what follows the name of either kind of member, or of one of them.
_NAME_ENDS = {shape: re.compile(rf"\b{shape}") for shape in ("", _PROPERTY, _OPERATION)}


class CardLines:
    """The lines of one markdown model document, which place each class it describes at its card: the class at the
    heading that names it, through the line before the next heading of its level or above; and each operation and
    property at the line in that card that declares it."""

    def __init__(self, text: str) -> None:
        self._lines = text.splitlines()
        # Each heading: its line number, counted from 1, its level, and its text without stereotypes or marks.
        self._headings = [
            (number, len(found.group(1)), self._plain(found.group(2)))
            for number, found in ((index, _HEADING.match(line)) for index, line in enumerate(self._lines, start=1))
            if found
        ]

    def place_every_class(self, model: CleanEngineeringModel) -> CleanEngineeringModel:
        """model, read from this document's text, with every class it holds at its card's lines (``place``)."""
        for oclass in (oclass for module in model.modules for oclass in module.classes):
            self.place(oclass)
        return model

    def place(self, oclass: OoadClass) -> None:
        """Put the class at its card's lines, and each of its members at the line that declares it; a class no heading
        names stays where its parser left it. The class keeps the card's lines as its source, so the facts its source
        gives read the card."""
        card = self.card_of(oclass.name)
        if card is not None:
            self.place_at(oclass, card)

    def place_at(self, oclass: OoadClass, card: tuple[int, int]) -> None:
        """Put the class at card, the first and last line of its card, and each of its members at the line there that
        declares it."""
        oclass.line, oclass.end_line = card
        for declared_as, members in ((_PROPERTY, oclass.public_properties), (_OPERATION, oclass.operations)):
            for member in members:
                member.line = member.end_line = self._member_line(member.name, card, declared_as)
        for operation in oclass.operations:
            operation.line_count = 1
        for concept in oclass.concepts:
            concept.line = self._concept_line(concept.name, card)
        oclass.source_facts.take_lines(self._lines)

    def card_of(self, name: str) -> tuple[int, int] | None:
        """The first and last line of the class card called name: the deepest heading whose first word is name, or that
        reads name whole, as a section read as a class is named by its words (`What a practice declares on its
        PracticeGuidance`, `GraphReads (graph_reads.py)`), as a card sits under the module or aggregate that may share
        its name; none when no heading names it. A class no heading places keeps no line, which a graph read back from
        its saved file holds as the document's first, so an edit of it would write on another card (card b79f8c85c203)."""
        named = [(number, level) for number, level, text in self._headings if name in (self._first_word(text), text)]
        return self._lines_under(max(named, key=lambda found: (found[1], -found[0]))) if named else None

    def member_line(self, class_name: str, name: str) -> int | None:
        """The line that declares the member called name on the card of the class called class_name; none when no card
        of that class declares it, or writes it with no `------` above it, where a card lists its constructor alone."""
        card = self.card_of(class_name)
        line = self._member_line(name, card) if card is not None else None
        if card is None or line == card[0]:
            return None
        is_listed = name == class_name or any(_SECTIONS.match(each) for each in self._lines[card[0] : line])
        return line if is_listed else None

    def section_of(self, name: str) -> tuple[int, int] | None:
        """The first and last line of the section whose heading reads name, such as an aggregate's: the shallowest such
        heading, as the cards inside it may share its name; none when no heading reads it."""
        named = [(number, level) for number, level, text in self._headings if text == name]
        return self._lines_under(min(named, key=lambda found: (found[1], found[0]))) if named else None

    def _lines_under(self, heading: tuple[int, int]) -> tuple[int, int]:
        """The heading's line, through the last line with text before the next heading of its level or above."""
        number, level = heading
        following = (other for other, other_level, _name in self._headings if other > number and other_level <= level)
        end = next(following, len(self._lines) + 1) - 1
        while end > number and not self._lines[end - 1].strip():
            end -= 1
        return number, end

    def _member_line(self, name: str, card: tuple[int, int], declared_as: str = "") -> int:
        """The line in the card that declares the member called name, as a property or an operation when declared_as says
        so, since a class may hold one of each called `received`; a line that declares the other when none does, then
        one that writes a private member without its underscore (`- words(): int` for `_words`), else the card's
        heading."""
        first, last = card
        # Each line's name is found where its start ends (``_member_starts``): a pattern made for each name and shape,
        # four for some members, missed the cache of patterns, and placing the members of the model document a class
        # rename wrote took 0.07 s of the rename of the class with the most arrows (card 80a52d31028f).
        starts = [(number, at) for number in range(first + 1, last + 1) if (at := self._member_starts[number - 1]) is not None]
        for spelled, shape in ((name, declared_as), (name, ""), (name.lstrip("_") or name, declared_as), (name.lstrip("_") or name, "")):
            ends = _NAME_ENDS[shape]
            line = next((number for number, at in starts if self._lines[number - 1].startswith(spelled, at) and ends.match(self._lines[number - 1], at + len(spelled))), None)
            if line is not None:
                return line
        return first

    @cached_property
    def _member_starts(self) -> list[int | None]:
        """Where the member's name begins on each line, by its index, past the start of a member line (``_MEMBER_START``);
        none on a line that is no member line."""
        return [found.end() if (found := _MEMBER_START.match(line)) else None for line in self._lines]

    def _concept_line(self, name: str, card: tuple[int, int]) -> int:
        """The line in the card that names the concept called name, its `// Lines` heading; the card's heading when none
        does."""
        pattern = re.compile(rf"^//\s*{re.escape(name)}\s*$")
        first, last = card
        return next((number for number in range(first + 1, last + 1) if pattern.match(self._lines[number - 1])), first)

    def _plain(self, heading: str) -> str:
        return without_marks(heading).replace("*", "").replace("`", "").strip()

    def _first_word(self, text: str) -> str:
        found = _HEADING_NAME.search(text)
        return found.group(0) if found else ""


class CardPlaces:
    """The place each class card of one model document was given by its node in the knowledge graph, by the line the
    card starts on: what a render's worker process is handed with the document, which it reads as the graph's reading
    reads it (*CardLines*), so each class it reads takes the place of the card at its line, never by its name."""

    def __init__(self, places: dict[int, LinkTarget]) -> None:
        self._places = dict(places)

    @classmethod
    def of(cls, classes: Iterable[OoadClass]) -> "CardPlaces":
        """The places classes, each at its card's line, carry."""
        return cls({oclass.line: oclass.node_place for oclass in classes if oclass.line and oclass.node_place is not None})

    @classmethod
    def from_text(cls, text: str) -> "CardPlaces":
        return cls({int(line): LinkTarget.from_record(place) for line, place in json.loads(text).items()})

    @property
    def text(self) -> str:
        return json.dumps({str(line): place.record() for line, place in self._places.items()})

    def give(self, document: str, classes: Iterable[OoadClass]) -> None:
        """Place each of classes, read from document, at its card's lines, and give it the place held for that line;
        a class whose line holds none carries no place."""
        lines = CardLines(document)
        for oclass in classes:
            lines.place(oclass)
            oclass.node_place = self._places.get(oclass.line or 0)
