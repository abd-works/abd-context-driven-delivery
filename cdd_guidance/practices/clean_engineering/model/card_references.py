"""CardReferences. Where the cards of other classes name a class: a member typed by it, an operation that takes, answers or
calls it, and a class that extends it, so a rename of the class leaves no card naming one that is gone (card
e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator

from cdd_guidance.practices.clean_engineering.model.card_headings import Called, CardHeadings
from cdd_guidance.practices.clean_engineering.model.source_facts import BodyFingerprint

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from harness.graph.graph import Node

# The facts of a class or a member that write a class's name as its card does.
_NAMING_FACTS = ("bases", "value_type", "return_type", "type_hint", "callees", "card_line", "held_fields")
_HEADING = re.compile(r"#+\s+\**(?P<name>[\w$]*)")
# What a card writes of a class after its heading: its sections of members, each under a line of dashes.
_DIVIDER = re.compile(r"-{3,}\s*$")
_NOTE = re.compile(r"\s*//")
# A member a card writes before any section, `+ job: Job` with no `------` above it; a `- ` line there is prose.
_MEMBER_ABOVE = re.compile(r"\s*\+\s")
# The texts in quotes a parameter or a field is given by default, in `+ made(name: str = "Job"): None`; a type may be in
# quotes too.
_TEXT = r"""(?:"[^"]*"|'[^']*')"""
# Where a link leads, `(../shop/.context/shop-model.md#ledger)`.
_TARGET = re.compile(r"(?<=\])\([^)\s]*\)")
_GIVEN = re.compile(rf"=(?![=>])\s*[\w.]*[(\[{{]*\s*(?P<texts>{_TEXT}(?:\s*,\s*{_TEXT})*)")


class CardLine:
    """A line of a class's card that names a class: the model document, the line's number and text, and the card's
    heading, the line it is on and the name of the class it cards."""

    def __init__(self, document: Path, at: int, text: str, heading: int, carded: str) -> None:
        self.document = document
        self.at = at
        self.text = text
        self.heading = heading
        self.carded = carded

    def renamed(self, old: str, new: str, kept: "Iterable[tuple[int, int]]" = ()) -> str:
        """The line with new in place of old wherever it names the class; in a heading, what the class extends alone.
        kept are where the words of each link to another class's card start and end, left as they are."""
        head = len(self.text.partition(":")[0]) if self.at == self.heading else 0
        return _renamed(self.text, old, new, [(0, head), *kept])


class CardReferences:
    """The lines of every model document that name the class references finds, called old, on a card: those that mean
    the class are written, and those of which nothing says which class they mean are told. named is the code the graph's
    edges to the class keep, by file. Found before any code is written, since it is the code's imports that say which
    class of a name a card means."""

    def __init__(self, references: "ClassReferences", old: str, named: dict[Path, set[int]]) -> None:
        self._references = references
        self._old = old
        self._named = named
        self._headings = CardHeadings(references)
        # The documents written, by their paths from the project, for the graph to read again.
        self.files_written: list[str] = []

    def renamed(self, new: str, are_written: bool = True) -> list[str]:
        """Write new in each line that means the class, with what the graph holds of the card's class and its members,
        and have each link of any document to a heading the rename gives other words lead to it still; answer each other
        line whose card and code do not say which class it means, such as one no code declares yet, as
        `desk/.context/desk-model.md line 6: + last: OrderLine`. When no card is written, each line that means the class
        is answered with them."""
        written: dict[Path, list[str]] = {}
        reworded: dict[Path, dict[int, str]] = self._own_heading_named(new) if are_written else {}
        left, cards = [], set()
        # The lines that mean another class, by document.
        self.others: dict[Path, set[int]] = {}
        for line in list(self._lines()):
            means = self._means_the_class(line)
            if means and are_written:
                lines = written.setdefault(line.document, list(self._references.lines_now(line.document)))
                now = line.renamed(self._old, new, self._links_to_others(line))
                lines[line.at - 1] = lines[line.at - 1].replace(line.text, now)
                cards.add((line.document, line.heading))
                if line.at == line.heading:
                    reworded.setdefault(line.document, {})[line.at] = lines[line.at - 1]
            elif means is not False:
                left.append(f"{self._references.relative(line.document)} line {line.at}: {line.text.strip()}")
            else:
                self.others.setdefault(line.document, set()).add(line.at)
        for document, lines in (self._headings.followed(reworded, written, Called(self._own_heading, self._old, new)) if reworded else {}).items():
            # Read again first when another hand changed it, which leaves its links where they stand on their lines.
            self._references.lines_now(document)
            written[document] = lines
        for document, lines in written.items():
            self._references.texts.write(document, lines)
        for document, heading in cards:
            self._taken(self._references.relative(document), heading, new)
        self.files_written = [self._references.relative(document) for document in written]
        return left

    @cached_property
    def _own_heading(self) -> tuple[Path, int] | None:
        """The document and line of the heading of the class's own card; none when no card describes it."""
        place = self._references.card
        return (self._references.file_at(place.file), place.line) if place is not None else None

    def _own_heading_named(self, new: str) -> dict[Path, dict[int, str]]:
        """The heading of the class's own card as its rename to new writes it, by its document and line."""
        place = self._references.card
        if place is None:
            return {}
        document = self._references.file_at(place.file)
        text = self._references.document_lines(document)[place.line - 1]
        # A rename made on the card writes its heading first; one made by the code comes before it.
        names_new = _word(self._old).search(text.partition(":")[0]) is None
        self._headings.read_as(document, place.line, _word(new).sub(self._old, text, count=1) if names_new else text)
        return {document: {place.line: text if names_new else _word(self._old).sub(new, text, count=1)}}

    def _lines(self) -> Iterator[CardLine]:
        """Each line of a card that names old as a class: its heading, after the class's own name, and each line under
        its sections, or one that writes a member above them, but a note and the constructor of the class itself."""
        for document in self._references.every_model_document:
            lines = self._references.document_lines(document)
            if _word(self._old).search("".join(lines)):
                yield from self._lines_in(document, lines)

    def _lines_in(self, document: Path, lines: list[str]) -> Iterator[CardLine]:
        heading, carded, is_under_section = 0, "", False
        for at, text in enumerate(lines, 1):
            text = text.rstrip("\r\n")
            headed = _HEADING.match(text)
            if headed:
                heading, carded, is_under_section = at, headed["name"], False
            elif _DIVIDER.match(text):
                is_under_section = heading > 0
            is_listed = is_under_section or heading > 0 and _MEMBER_ABOVE.match(text) is not None
            if self._is_heading_naming(text) if headed else is_listed and self._is_member_naming(text):
                yield CardLine(document, at, text, heading, carded)

    def _is_heading_naming(self, text: str) -> bool:
        return _word(self._old).search(text.partition(":")[2]) is not None

    def _is_member_naming(self, text: str) -> bool:
        constructor = re.compile(rf"\s*[+#~-]?\s*{re.escape(self._old)}\(")
        return not _NOTE.match(text) and not constructor.match(text) and _renamed(text, self._old, "") != text

    ## which class a card means

    def _means_the_class(self, line: CardLine) -> bool | None:
        """Whether line means the class by old, as its own links to a class's card say, else as the graph links the
        card's class, else as the code that declares the card's class imports the name, else as the code of the card's
        module does, else as the document that holds the class's own card does; None when none of them says."""
        linked = self._said_by_links(line)
        if linked is not None:
            return linked
        card = (self._references.relative(line.document), line.heading)
        if card in self._cards_linked or card in self._cards_linked_to_another:
            return card in self._cards_linked
        said = self._said_by_code(line)
        return True if said is None and line.document in self._own_documents else said

    def _said_by_links(self, line: CardLine) -> bool | None:
        """Whether a link of line that names old leads to the class's own card; None when none does and line names old
        outside its links to other cards too."""
        if any(is_own for _at, is_own in self._links_naming(line)):
            return True
        return False if line.renamed(self._old, "", self._links_to_others(line)) == line.text else None

    def _links_to_others(self, line: CardLine) -> list[tuple[int, int]]:
        """Where the words of each link of line that names another class called old start and end."""
        return [at for at, is_own in self._links_naming(line) if not is_own]

    def _links_naming(self, line: CardLine) -> list[tuple[tuple[int, int], bool]]:
        """Where the words of each link of line that names old and leads to a heading start and end, and whether that
        is the heading of the class's own card."""
        own = self._own_heading
        naming = (link for link in self._headings.links_in(line.document, line.text) if _word(self._old).search(link.words))
        return [(link.words_at, link.leads_to == own) for link in naming if link.leads_to is not None]

    def _said_by_code(self, line: CardLine) -> bool | None:
        """Whether the code that declares the card's class means the class by old, else the code of the card's module."""
        module = line.document.parent.parent
        declaring = re.compile(rf"\b(?:class|interface|enum|struct|record|type)\s+{re.escape(line.carded)}\b")
        said = self._said_by(path for path, text in self._naming if module in path.parents and declaring.search(text))
        return said if said is not None else self._said_by(path for path, _ in self._naming if path.parent == module)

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
        owners = (_class_of(edge.parent) for node in nodes for edge in self._references.edges_to(node))
        return {(place.file, place.line) for owner in owners if owner is not None and (place := owner.places.get("markdown")) is not None}

    ## what the graph holds

    def _taken(self, document: str, heading: int, new: str) -> None:
        """Have the graph hold each node carded at that line of document, its members and their parameters, naming new,
        as a read of the card now does."""
        lines = self._references.lines_now(self._references.file_at(document))
        for owner in self._references.nodes_carded_at(document, heading):
            members = _parts_of(owner, "Property", "Operation")
            # Some practices keep a card's parameters on its operation alone, with no node of their own.
            parameters = [each for member in members for each in (*_parts_of(member, "Parameter"), *getattr(member, "parameters", ()))]
            for node in (owner, *members, *parameters):
                self._node_taken(node, new)
            for operation in members:
                if operation.type == "Operation" and operation.source.file == document:
                    # A card writes no body, so what two copies of an operation share there is its lines.
                    written = "".join(lines[operation.source.start_line - 1 : operation.source.end_line])
                    operation.keep_fact("body_fingerprint", BodyFingerprint(written).of_span())

    def _node_taken(self, node: "Node", new: str) -> None:
        """Keep new in place of old in each fact of node that names a class. A fact its node works out from others, as
        an operation's line on its card from its parameters, follows them."""
        for fact in _NAMING_FACTS:
            worked_out = isinstance(declared := getattr(type(node), fact, None), property) and declared.fset is None
            if not worked_out and node.has_fact(fact) and (now := self._renamed_in(node.get_fact(fact), new)) != node.get_fact(fact):
                node.keep_fact(fact, now)
        self._written_type_taken(node, new)

    def _written_type_taken(self, node: "Node", new: str) -> None:
        """Keep new in place of old in the type node's card writes after its name, which a property answers as its
        value's type and writes on its line, and which no fact of a property saves: a property no code declares, read
        from its card alone, would else be typed by the class's old name until its card is read again."""
        written = getattr(node, "type_hint", None)
        if "type_hint" in node.graph_facts or not isinstance(written, str) or (now := _renamed(written, self._old, new)) == written:
            return
        in_graph = node.practice.reading.in_graph
        node.graph.build.setting_fact(node, "value_type", written, now)
        in_graph.touched.note(node)
        node.type_hint = now

    def _renamed_in(self, value: object, new: str) -> object:
        """value, the text a fact holds, or a list or a dict of them, with new in place of old."""
        if isinstance(value, str):
            return _renamed(value, self._old, new)
        if isinstance(value, list):
            return [self._renamed_in(each, new) for each in value]
        return {key: self._renamed_in(each, new) for key, each in value.items()} if isinstance(value, dict) else value


def _word(name: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")


def _parts_of(node: "Node", *kinds: str) -> "list[Node]":
    """The nodes of kinds that node holds."""
    return [edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.child.type in kinds]


def _class_of(node: "Node | None") -> "Node | None":
    """The class node is, or is a part of at any depth."""
    while node is not None and node.type in ("Parameter", "Property", "Operation"):
        node = node.practice.reading.in_graph.edge_index.direct_parent(node)
    return node


def _renamed(text: str, old: str, new: str, kept: "Iterable[tuple[int, int]]" = ()) -> str:
    """text, a line of a card or a fact of one, with new in place of old wherever it names the class: not in a text a
    parameter or a field is given by default, `"Job"`, which is no class, nor in the file or heading a link leads to,
    nor between the starts and ends of kept. A type may be written in quotes."""
    left = [*kept, *(found.span("texts") for found in _GIVEN.finditer(text)), *(found.span() for found in _TARGET.finditer(text))]
    return _word(old).sub(lambda found: found.group() if any(start <= found.start() < end for start, end in left) else new, text)
