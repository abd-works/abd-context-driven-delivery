"""MovedCards and CardsOfFolder. The cards of classes whose code goes to another module, taken to the model document that
describes them there, with each link to one, and each link it writes, leading where it led (cards fd950eebb615 and
456322f0d755)."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, NamedTuple
from urllib.parse import unquote

from harness.annotations.name import Name
from harness.graph.skipped_folders import CONTEXT_FOLDER, WALKS, scanned_files
from harness.markdown.markdown import MarkdownText

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

# How a model document of a folder is named, in the folder's .context.
MODEL_DOCUMENTS = "*-model.md"
# A link to a heading of its own document, to another file, or to a heading there, but not to an address or a path from
# the root: its file and its anchor.
_LINK = re.compile(r"(?<=\]\()(?![A-Za-z][A-Za-z0-9+.-]*:|/)(?P<file>[^)#\s]*)(?:#(?P<anchor>[^)\s]+))?(?=\))")


class CardAt(NamedTuple):
    """Where a card is: its document, by its path from the project, and the line of its heading."""

    document: str
    line: int


class MovedCards:
    """The text of every document once cards, each taken to the document it goes to, are there. text_of gives what a
    document says now, by its path from the project."""

    def __init__(self, cards: Mapping[CardAt, str], text_of: Callable[[str], str]) -> None:
        self._cards, self._text_of = cards, text_of
        self._lines = {document: text_of(document).splitlines() for document in self.documents}
        # The lines of each document as they stand after the move, each by where it was; none for a blank line between.
        self._order: dict[str, list[CardAt | None]] = {document: [CardAt(document, at) for at in range(1, len(lines) + 1)] for document, lines in self._lines.items()}
        for target in dict.fromkeys(cards.values()):
            self._taken_to(target, sorted(card for card, to in cards.items() if to == target))
        self._leads = self._headings_followed()

    def _headings_followed(self) -> dict[tuple[str, str], tuple[str, str]]:
        """Where each heading a link may lead to is after the move, by the document and the anchor the link names."""
        then = {self._order[document][line - 1]: (document, anchor) for document in self._order for anchor, line in _anchors("\n".join(map(self._line, self._order[document]))).items()}
        return {(document, anchor): then[CardAt(document, line)] for document, lines in self._lines.items() for anchor, line in _anchors("\n".join(lines)).items()}

    @property
    def documents(self) -> list[str]:
        """Each document a card leaves, and each one goes to."""
        return list(dict.fromkeys([*(card.document for card in self._cards), *self._cards.values()]))

    def texts(self, linking: Iterable[str]) -> dict[str, str]:
        """Each document the move changes with its new text: those of the cards, and of linking, the others of the project
        that may link to one of them, each whose links follow."""
        found = {}
        for document, order in self._order.items():
            lines = [self._led(self._line(line), line.document if line else document, document) for line in order]
            found[document] = self._as_written(document, lines)
        for document in linking:
            if document not in found:
                found[document] = "".join(self._led(line, document, document) for line in self._text_of(document).splitlines(keepends=True))
        return {document: text for document, text in found.items() if text != self._text_of(document)}

    def _taken_to(self, target: str, cards: list[CardAt]) -> None:
        """Take the lines of cards, each its heading with all under it, out of their documents and put them at the end
        of target, a blank line above each."""
        for card in cards:
            order = self._order[card.document]
            first, last = MarkdownText("\n".join(self._lines[card.document])).section_lines(card.line)
            block = [CardAt(card.document, at) for at in range(first, last + 1)]
            start = order.index(block[0])
            after = start + len(block)
            while after < len(order) and not self._line(order[after]).strip():
                after += 1
            del order[start:after]
            for each in {card.document, target}:
                while self._order[each] and not self._line(self._order[each][-1]).strip():
                    self._order[each].pop()
            self._order[target] += [None, *block]

    def _line(self, line: CardAt | None) -> str:
        return self._lines[line.document][line.line - 1] if line is not None else ""

    def _as_written(self, document: str, lines: list[str]) -> str:
        """lines as document ends its own."""
        text = self._text_of(document)
        ending = "\r\n" if "\r\n" in text else "\n"
        return ending.join(lines) + (ending if text.endswith("\n") else "")

    def _led(self, line: str, was: str, now: str) -> str:
        """line, written in the document was, as the document now writes it: each of its links leads where it led."""

        def followed(link: re.Match) -> str:
            file, anchor = link["file"], link["anchor"]
            if not file and not anchor:
                return link[0]
            reached = posixpath.normpath(posixpath.join(posixpath.dirname(was), unquote(file))) if file else was
            to, named = self._leads.get((reached, unquote(anchor or "")), (reached, anchor))
            if to == reached and (posixpath.dirname(was) == posixpath.dirname(now) if file else was == now):
                return f"{file}#{named}" if anchor else file
            path = "" if to == now else posixpath.relpath(to, posixpath.dirname(now))
            return f"{path}#{named}" if anchor else path

        return _LINK.sub(followed, line)


def documents_linking(root: Path, documents: Iterable[str], text_of: Callable[[str], str]) -> list[str]:
    """Each markdown document of the project at root that names one of documents by its file name."""
    names = [PurePosixPath(document).name for document in documents]
    with WALKS.walked_once():
        files = [path.relative_to(root).as_posix() for path in scanned_files(root, {".md"}, entering_context=True)]
    return [file for file in files if any(name in text_of(file) for name in names)]


def document_describing(root: Path, folder: str) -> str | None:
    """The model document nearest above folder, a folder by its path from the project at root, or in it; none when none
    is."""
    for each in (PurePosixPath(folder), *PurePosixPath(folder).parents):
        if found := model_document_in(root / each):
            return found.relative_to(root).as_posix()
    return None


def model_document_in(folder: Path) -> Path | None:
    """The model document of folder: the one named for it where it has several, as `harness/graph` has `graph-model.md`
    beside two of its parts; else the first; none when it has none."""
    found = sorted((folder / CONTEXT_FOLDER).glob(MODEL_DOCUMENTS))
    return next((each for each in found if each.name == f"{Name(folder.name).kebab}{MODEL_DOCUMENTS[1:]}"), next(iter(found), None))


def leaves_its_document(document: str, folder: str) -> bool:
    """Whether a card in document, a model document, goes to another one once its class's code is in folder: document does
    not describe that folder, nor the whole project."""
    described, to = PurePosixPath(document).parent.parent, PurePosixPath(folder)
    return not (described == PurePosixPath(".") or described in (to, *to.parents))


class CardsOfFolder:
    """The cards that leave their documents as the folder at left goes to to, both by their paths from the project: those
    of the classes its code declares, in a model document outside it that describes the folder no more."""

    def __init__(self, reading: "PracticeReading", left: str, to: str) -> None:
        self._reading, self._left, self._to = reading, left, to
        self._root = Path(reading.in_graph.source_root)

    @property
    def found(self) -> dict[CardAt, str]:
        """Each card that leaves, with the folder its class's code goes to."""
        documents = self._documents_left
        if not documents:
            return {}
        reads = self._reading.graph.reads
        reads.open_files([self._root / document for document in documents])
        carded = {node.path.rpartition("/")[2] for node in self._classes if self._card_of(node, documents)}
        reads.open_files(self._reading.code_of_cards(self._root / self._left, carded))
        cards = {}
        for node in self._classes:
            card, declared = self._card_of(node, documents), next((place.file for place in node.places.values() if self._is_in_it(place.file)), None)
            if card is not None and declared is not None:
                cards[card] = f"{self._to}{posixpath.dirname(declared)[len(self._left):]}"
        return cards

    @property
    def _documents_left(self) -> list[str]:
        """The model documents of the folders above this one that describe it no more where it goes."""
        above = [each.as_posix() for each in PurePosixPath(self._left).parents]
        documents = [path.relative_to(self._root).as_posix() for folder in above for path in sorted((self._root / folder / CONTEXT_FOLDER).glob(MODEL_DOCUMENTS))]
        return [document for document in documents if leaves_its_document(document, self._to)]

    @property
    def _classes(self) -> list["Node"]:
        return self._reading.in_graph.nodes(self._reading.class_node_type)

    def _card_of(self, node: "Node", documents: list[str]) -> CardAt | None:
        place = node.places.get("markdown")
        return CardAt(place.file, place.line) if place is not None and place.file in documents else None

    def _is_in_it(self, file: str) -> bool:
        return file.startswith(f"{self._left}/")


def _anchors(text: str) -> dict[str, int]:
    """The line of each heading of text, by the anchor a link names it by."""
    return {section.anchor: section.start_line for section in MarkdownText(text).sections()}
