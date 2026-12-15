"""CardReferences. Where the cards of other classes name a class: a member typed by it, an operation that takes, answers or
calls it, and a class that extends it, so a rename of the class leaves no card naming one that is gone (card
e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from harness.graph.graph import Node

# The facts of a class or a member that write a class's name as its card does.
_NAMING_FACTS = ("bases", "value_type", "return_type", "type_hint", "callees", "card_line", "held_fields")
_HEADING = re.compile(r"#+\s+\**(?P<name>[\w$]*)")
# What a card writes of a class after its heading: its sections of members, each under a line of dashes.
_DIVIDER = re.compile(r"-{3,}\s*$")
_NOTE = re.compile(r"\s*//")


class CardLine:
    """A line of a class's card that names a class: the model document, the line's number and text, and the card's
    heading, the line it is on and the name of the class it cards."""

    def __init__(self, document: Path, at: int, text: str, heading: int, carded: str) -> None:
        self.document = document
        self.at = at
        self.text = text
        self.heading = heading
        self.carded = carded

    def renamed(self, old: str, new: str) -> str:
        """The line with new in place of old wherever it names the class, in a link's address to its card too; in a
        heading, what the class extends alone."""
        head, colon, rest = self.text.partition(":") if self.at == self.heading else ("", "", self.text)
        linked = re.sub(rf"(?<=#){re.escape(old.lower())}(?=\))", new.lower(), rest)
        return head + colon + _word(old).sub(new, linked)


class CardReferences:
    """The lines of every model document that name the class references finds, called old, on a card: those that mean
    the class are written, and those of which nothing says which class they mean are told. named is the code the graph's
    edges to the class keep, by file. Found before any code is written, since it is the code's imports that say which
    class of a name a card means."""

    def __init__(self, references: "ClassReferences", old: str, named: dict[Path, set[int]]) -> None:
        self._references = references
        self._old = old
        self._named = named

    def renamed(self, new: str) -> list[str]:
        """Write new in each line that means the class, with what the graph holds of the card's class and its members;
        answer each other line whose card and code do not say which class it means, such as one no code declares yet, as
        `desk/.context/desk-model.md line 6: + last: OrderLine`."""
        written: dict[Path, list[str]] = {}
        left, cards = [], set()
        for line in list(self._lines()):
            means = self._means_the_class(line)
            if means:
                lines = written.setdefault(line.document, list(self._references.lines_now(line.document)))
                lines[line.at - 1] = lines[line.at - 1].replace(line.text, line.renamed(self._old, new))
                cards.add((line.document, line.heading))
            elif means is None:
                left.append(f"{self._references.relative(line.document)} line {line.at}: {line.text.strip()}")
        for document, lines in written.items():
            self._references.texts.write(document, lines)
        for document, heading in cards:
            self._taken(self._references.relative(document), heading, new)
        return left

    def _lines(self) -> Iterator[CardLine]:
        """Each line of a card that names old as a class: its heading, after the class's own name, and each line under
        its sections but a note and the constructor of the class itself."""
        word = _word(self._old)
        constructor = re.compile(rf"\s*[+#~-]?\s*{re.escape(self._old)}\(")
        for document in self._references.every_model_document:
            lines = self._references.document_lines(document)
            if not word.search("".join(lines)):
                continue
            heading, carded, is_member = 0, "", False
            for at, text in enumerate(lines, 1):
                text = text.rstrip("\r\n")
                if headed := _HEADING.match(text):
                    heading, carded, is_member = at, headed["name"], False
                    is_naming = bool(word.search(text.partition(":")[2]))
                else:
                    is_member = is_member or (heading > 0 and _DIVIDER.match(text) is not None)
                    is_naming = is_member and not _NOTE.match(text) and not constructor.match(text) and bool(word.search(text))
                if is_naming:
                    yield CardLine(document, at, text, heading, carded)

    ## which class a card means

    def _means_the_class(self, line: CardLine) -> bool | None:
        """Whether line's card means the class by old, as the graph links the card's class, else as the code that
        declares the card's class imports the name, else as the code of the card's module does, else as the document
        that holds the class's own card does; None when none of them says."""
        card = (self._references.relative(line.document), line.heading)
        if card in self._cards_linked or card in self._cards_linked_to_another:
            return card in self._cards_linked
        module = line.document.parent.parent
        declaring = re.compile(rf"\b(?:class|interface|enum|struct|record|type)\s+{re.escape(line.carded)}\b")
        said = self._said_by(path for path, text in self._naming if module in path.parents and declaring.search(text))
        if said is None:
            said = self._said_by(path for path, _ in self._naming if path.parent == module)
        return True if said is None and line.document in self._own_documents else said

    @cached_property
    def _naming(self) -> list[tuple[Path, str]]:
        """Each code file whose text writes old, with its text."""
        word = _word(self._old)
        return [(path, text) for path, text in self._references.code_texts() if word.search(text)]

    def _said_by(self, files: Iterable[Path]) -> bool | None:
        """Whether files mean the class by old; None when they say nothing of it, or not the same."""
        means = {path in self._files_meaning for path in files if path in self._files_meaning or self._references.brings_in(path, self._old)}
        return means.pop() if len(means) == 1 else None

    @cached_property
    def _files_meaning(self) -> set[Path]:
        return self._references.files_meaning(self._old, self._named)

    @cached_property
    def _own_documents(self) -> set[Path]:
        """The document that holds the class's own card, when it cards no second class of the name."""
        place = self._references.card
        if place is None:
            return set()
        document = self._references.file_at(place.file)
        headings = [line for line in self._references.document_lines(document) if (headed := _HEADING.match(line)) and headed["name"] == self._old]
        return {document} if len(headings) <= 1 else set()

    @cached_property
    def _cards_linked(self) -> set[tuple[str, int]]:
        """The card of each class the graph says names the class."""
        return self._cards_naming(self._references.nodes_named)

    @cached_property
    def _cards_linked_to_another(self) -> set[tuple[str, int]]:
        """The card of each class the graph says names another class called old."""
        mine = {id(node) for node in self._references.nodes_named}
        return self._cards_naming(node for node in self._references.classes_named(self._old) if id(node) not in mine)

    def _cards_naming(self, nodes: "Iterable[Node]") -> set[tuple[str, int]]:
        """The card of each class that the graph's edges say names one of nodes: by itself, or by a member, or a
        parameter of one."""
        owners = (self._class_of(edge.parent) for node in nodes for edge in self._references.edges_to(node))
        return {(place.file, place.line) for owner in owners if owner is not None and (place := owner.places.get("markdown")) is not None}

    @staticmethod
    def _class_of(node: "Node") -> "Node | None":
        """The class node is, or is a part of at any depth."""
        index = node.practice.reading.in_graph.edge_index
        while node is not None and node.type in ("Parameter", "Property", "Operation"):
            node = index.direct_parent(node)
        return node

    ## what the graph holds

    def _taken(self, document: str, heading: int, new: str) -> None:
        """Have the graph hold each node carded at that line of document, and its members, naming new, as a read of the
        card now does."""
        for owner in self._references.nodes_carded_at(document, heading):
            members = (edge.child for edge in owner.practice.reading.in_graph.edge_index.leaving(owner) if edge.child.type in ("Property", "Operation"))
            for node in (owner, *members):
                for fact in _NAMING_FACTS:
                    if node.has_fact(fact) and (now := self._renamed_in(node.get_fact(fact), new)) != node.get_fact(fact):
                        node.set_fact(fact, now)

    def _renamed_in(self, value: object, new: str) -> object:
        """value, the text a fact holds, or a list or a dict of them, with new in place of old."""
        if isinstance(value, str):
            return _word(self._old).sub(new, value)
        if isinstance(value, list):
            return [self._renamed_in(each, new) for each in value]
        return {key: self._renamed_in(each, new) for key, each in value.items()} if isinstance(value, dict) else value


def _word(name: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")
