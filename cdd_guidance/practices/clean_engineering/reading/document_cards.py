"""DocumentCards. The class cards of one model document as a read read them, by which a refresh of the document tells
the cards a person changed from those still as they were."""

from __future__ import annotations

from harness.annotations.name import Name

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, OoadClass
from cdd_guidance.practices.clean_engineering.reading.kept_reads import text_digest

# The fact the code's node of a class a model document describes keeps of each document joined to it: by the
# document's path from the source root, a digest of what the read took from the document for the class (``read_of``).
CARD_READ_FACT = "card_read"


class DocumentCards:
    """The class cards of one model document's text, each class of model read from it at its card's lines. What the
    read takes from the document for a class is its card and every line with text that no card holds, such as the module
    headings and the words above the first card: a class whose card and those lines read as before reads as before, wherever its
    card now sits. A refresh of a reworded document reads again the code of only the classes whose card changed, and
    keeps the others' code nodes, which take the card's new place: reading the code of every class the document
    describes took most of six seconds of an add after a hand edit of a model document (card 3f1a7a65122c)."""

    def __init__(self, text: str, model: CleanEngineeringModel) -> None:
        self._lines = text.splitlines()
        self._classes = [oclass for module in model.modules for oclass in module.classes]
        carded = {number for oclass in self._classes if oclass.line for number in range(oclass.line, (oclass.end_line or oclass.line) + 1)}
        # A blank line no card holds, as between two cards, reads as nothing, so taking a card out changes no other card.
        self._outside = "\n".join(line for number, line in enumerate(self._lines, start=1) if number not in carded and line.strip())

    def read_of(self, oclass: OoadClass) -> str:
        """A digest of what a read takes from the document for oclass, one of its classes: its card's lines and every
        line with text that no card holds."""
        card = self._lines[oclass.line - 1 : oclass.end_line or oclass.line] if oclass.line else []
        return text_digest("\n".join([self._outside, "\0", *card])).hex()

    def reads_by_name(self) -> dict[str, list[str]]:
        """What a read takes for each class, by the kebab case of its name, by which a class of the code is joined to
        its card; a name two cards give holds both."""
        found: dict[str, list[str]] = {}
        for oclass in self._classes:
            found.setdefault(Name(oclass.name).kebab, []).append(self.read_of(oclass))
        return found
