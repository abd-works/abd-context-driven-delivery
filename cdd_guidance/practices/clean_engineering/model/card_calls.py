"""CardCalls, CardCall. The calls written under the operations of the cards, `-> [Job](job-model.md#job).run()`, that name
a member of a class: those a rename of the member writes with it, and those of which nothing says the class (card
e8ba6f4fecb3)."""

from __future__ import annotations

import re
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator, NamedTuple

from cdd_guidance.practices.clean_engineering.model.card_headings import CardHeadings
from harness.markdown.markdown import link_words

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from harness.graph.graph import Node

_HEADING = re.compile(r"#+\s+\**(?P<name>[\w$]*)")
_CALL_LINE = re.compile(r"\s*->\s*")
# The member of a card its calls are written under, `+ add(book: Book): None`.
_MEMBER = re.compile(r"\s*(?:[-*]\s+)?[+#~-]\s*(?:<<[^>]*>>\s*)?(?P<name>[\w$]+)\s*[:(]")
_LINK = re.compile(r"\[[^\]]*\]\([^)]*\)$")
_TEXT_OR_TARGET = re.compile(r"(?<=\])\([^)\s]*\)|\"[^\"]*\"|'[^']*'")
_WORD = re.compile(r"[A-Za-z_$][\w$]*$")
# What a call is read after: the arrow, the `,` or `|` after the call before it, or the bracket around its arguments.
_STARTS_A_CALL = re.compile(r"(?:->|[,|(=:])\s*$")
# What ends a call written with no arguments, `-> balance` or `-> balance, total (both as they were)`.
_ENDS_A_CALL = re.compile(r"\s*(?:$|[.,|()])")
_ITSELF = ("self", "this", "cls")
_MAYBE_NONE = re.compile(r"\s*\|\s*(?:None|null|undefined)\b|\b(?:None|null|undefined)\s*\|\s*|[?!]$")
_OPTIONAL = re.compile(r"Optional\[(?P<of>.*)\]$")
_TYPE_NAME = re.compile(r"[A-Za-z_$][\w$]*")
_MEMBERS = ("Operation", "Property")
_LINEAGE = ("baseClass", "realizes")


class CardCall(NamedTuple):
    """A place in a line of a card that names the member: the document, the line's number and text, where in the line,
    the line its card is headed on, the name of the member the line is written under, and the member's name as the line
    spells it, `words` for a private `_words` on a card that writes no underscore."""

    document: Path
    at: int
    text: str
    start: int
    heading: int
    under: str
    name: str


class CardCalls:
    """The calls on every model document of one of members, the members of one name that override one another, on an object
    of the class that declares it, found while the graph and the cards hold them by the name they have."""

    def __init__(self, references: "ClassReferences", members: "list[Node]") -> None:
        self._references = references
        self._old = members[0].name
        self._spellings = list(dict.fromkeys((self._old, self._old.lstrip("_") or self._old)))
        self._headings = CardHeadings(references)
        # The documents written, by their paths from the project, for the graph to read again.
        self.files_written: list[str] = []
        self._calls = list(self._found())
        self._read_for(self._calls)
        # The class of each member, and for a class of the code another practice's node is too, that node.
        owners = [owner for member in members if (owner := self._owner_of(member)) is not None]
        self._renamed_on = {id(each) for owner in (*owners, *references.nodes_named) for each in self._same_class(owner)}
        means = [(call, self._is_of_the_class(call)) for call in self._calls]
        self._meant = [call for call, is_meant in means if is_meant]
        # The lines whose calls are of another class's member, by document.
        self.others: dict[Path, set[int]] = {}
        for call, is_meant in means:
            if is_meant is False:
                self.others.setdefault(call.document, set()).add(call.at)
        # A public name of other objects is named of none of them, unless it is spelled as the member is.
        self._not_told = [call for call, is_meant in means if is_meant is None and call.name == self._old]

    def renamed(self, new: str, are_written: bool = True) -> list[str]:
        """Write new at each call of one of the members; answer each other line that names the member on an object whose
        class neither the link, the card nor the graph says, such as `desk/.context/desk-model.md line 9: -> job.run()`.
        When no card is written, the lines that call the member are answered with them."""
        left = [*self._not_told, *([] if are_written else self._meant)]
        written: dict[Path, list[str]] = {}
        for call in reversed(self._meant if are_written else []):
            lines = written.setdefault(call.document, list(self._references.lines_now(call.document)))
            line = lines[call.at - 1]
            # From the last place of a line to its first, so a place written moves none still to be.
            end = call.start + len(call.name)
            if line[:end] == call.text[:end]:
                lines[call.at - 1] = f"{line[: call.start]}{new if call.name == self._old else new.lstrip('_')}{line[end:]}"
            else:
                left.append(call)
        for document, lines in written.items():
            self._references.texts.write(document, lines)
        self.files_written = [self._references.relative(document) for document in written]
        told = {(call.document, call.at): call.text.strip() for call in sorted(left)}
        return [f"{self._references.relative(document)} line {at}: {text}" for (document, at), text in told.items()]

    ## the calls

    def _found(self) -> Iterator[CardCall]:
        """Each place of a call line that names old as a call, an operation's or a property's, and not in prose."""
        naming = re.compile(rf"->.*(?<![\w$])(?:{'|'.join(map(re.escape, self._spellings))})(?![\w$])")
        for document in self._references.every_model_document:
            lines = self._references.document_lines(document)
            if not naming.search("".join(lines)):
                continue
            heading, under = 0, ""
            for at, text in enumerate(lines, 1):
                if headed := _HEADING.match(text):
                    heading, under = at, ""
                elif _CALL_LINE.match(text):
                    for start, name in self._called_in(text.rstrip("\r\n")):
                        yield CardCall(document, at, text.rstrip("\r\n"), start, heading, under, name)
                elif not headed and (member := _MEMBER.match(text)):
                    under = member["name"]

    def _called_in(self, text: str) -> Iterator[tuple[int, str]]:
        left = [found.span() for found in _TEXT_OR_TARGET.finditer(text)]
        for found in re.finditer(rf"(?<![\w$])(?:{'|'.join(map(re.escape, self._spellings))})(?![\w$])", text):
            before, after = text[: found.start()], text[found.end() :]
            if any(start <= found.start() < end for start, end in left) or after.startswith("](") or before.endswith("["):
                continue
            is_first = re.fullmatch(r"\s*->\s*|.*[,|]\s*", before) is not None and _is_outside_brackets(before)
            if before.endswith(".") or after.startswith("(") or is_first:
                yield found.start(), found.group()

    ## whose member a call names

    def _is_of_the_class(self, call: CardCall) -> bool | None:
        """Whether call is of one of the members; None when nothing says of what class the object it is made on is."""
        before, after = call.text[: call.start], call.text[call.start + len(call.name) :]
        own = self._carded(call.document, call.heading)
        if not before.endswith("."):
            if not after.startswith("(") and not _ENDS_A_CALL.match(after) or not _STARTS_A_CALL.search(before):
                return None
            return self._holds(own, call)
        receiver = _receiver_of(before[:-1])
        if receiver is None:
            return None
        return self._holds(self._classes_of(receiver, call, own), call)

    def _holds(self, classes: "Classes", call: CardCall) -> bool | None:
        """Whether the member an object of one of classes answers to is one of the members."""
        if classes.are_not_told:
            return None
        if call.name != self._old and any(member.name == call.name for each in classes.nodes for member in self._members_of(each)):
            return False
        said = {self._is_renamed_on(each) for each in classes.nodes}
        if classes.is_collection:
            return None if said - {False} else False
        return said.pop() if len(said) == 1 else None if said else False

    def _is_renamed_on(self, declared: "Node", seen: "frozenset[int]" = frozenset()) -> bool | None:
        """Whether the member of the name that declared has, its own or one it takes from a class it extends, is one of
        the members; None when it has none and the graph does not hold a class it extends."""
        if id(declared) in self._renamed_on:
            return True
        if any(member.name == self._old for member in self._members_of(declared)):
            return False
        edges = [edge for each in self._same_class(declared) for edge in self._references.edges_from(each)]
        bases = [edge.child for edge in edges if edge.kind in _LINEAGE and id(edge.child) not in seen]
        said = [self._is_renamed_on(base, seen | {id(declared)}) for base in bases]
        written = [base for base in declared.get_fact("bases") or [] if "=" not in str(base)] if declared.has_fact("bases") else []
        if True in said:
            return True
        return None if None in said or len(written) > len(bases) else False

    ## the class of an object

    def _classes_of(self, receiver: "list[str]", call: CardCall, own: "Classes") -> "Classes":
        """The class of the object receiver, the parts of a chain such as ``[Job](#job)``, ``trip`` and ``job()``, is."""
        first, *rest = receiver
        if _LINK.match(first):
            held = self._linked(call.document, first)
        elif first in _ITSELF:
            held = own
        elif first == "super()":
            held = Classes([edge.child for node in own.nodes for edge in self._references.edges_from(node) if edge.kind in _LINEAGE])
            held.are_not_told = not held.nodes
        else:
            held = self._first_named(first, call, own)
        for part in rest:
            held = self._answered_by(held, _name_of(part))
        return held

    def _first_named(self, part: str, call: CardCall, own: "Classes") -> "Classes":
        """What the first part of a chain is: a parameter of the operation the call is written under, a property or an
        operation of the card's class, or the class of that name."""
        name = _name_of(part)
        if not part.endswith(")"):
            for parameter in self._parameters(own, call.under):
                if parameter.name == name:
                    return self._typed(getattr(parameter, "type_hint", "") or "", parameter, call.document)
        held = self._answered_by(own, name)
        if not held.are_not_told:
            return held
        return self._named(name, own.nodes) if name[:1].isupper() else NOT_TOLD

    def _parameters(self, own: "Classes", operation: str) -> "list[Node]":
        members = [member for node in own.nodes for member in self._members_of(node) if member.name == operation]
        return [edge.child for member in members for edge in self._references.edges_from(member) if edge.kind == "hasParameter"]

    def _answered_by(self, classes: "Classes", name: str) -> "Classes":
        """What the member called name of an object of classes holds or answers."""
        if classes.are_not_told or classes.is_collection:
            return NOT_TOLD
        waiting, seen = list(classes.nodes), set()
        while waiting:
            declared = waiting.pop(0)
            if id(declared) in seen:
                continue
            seen.add(id(declared))
            for member in self._members_of(declared):
                if member.name == name:
                    said = next((said for fact in ("type_hint", "value_type", "return_type") if isinstance(said := getattr(member, fact, None), str) and said), "")
                    document = self._document_of(declared)
                    return self._typed(said, member, document)
            waiting += [edge.child for each in self._same_class(declared) for edge in self._references.edges_from(each) if edge.kind in _LINEAGE]
        return NOT_TOLD

    def _typed(self, written: str, typed: "Node", document: "Path | None") -> "Classes":
        """The class written, the type a card or code gives typed, names: one, or for a list or another type that holds
        several objects, each class it names (``is_collection``). A type that is no class of the project is none."""
        if not written.strip():
            return NOT_TOLD
        said = _MAYBE_NONE.sub("", written.strip().strip("\"'")).strip()
        said = optional["of"].strip() if (optional := _OPTIONAL.match(said)) else said
        if _LINK.fullmatch(said) and document is not None and not (linked := self._linked(document, said)).are_not_told:
            return linked
        said = link_words(said).strip("\"'")
        if re.fullmatch(r"[\w$.]+", said):
            return self._named(said.rsplit(".", 1)[-1], [typed], is_type=True)
        named = [self._named(name, [typed], is_type=True) for name in dict.fromkeys(_TYPE_NAME.findall(said))]
        if any(each.are_not_told for each in named):
            return NOT_TOLD
        return Classes([node for each in named for node in each.nodes], is_collection=True)

    def _named(self, name: str, by: "Iterable[Node]", is_type: bool = False) -> "Classes":
        """The class by, nodes of the graph, mean by name: the one called it that their links lead to, else the one of
        the project; a type that no class of the project has the name of is none of them."""
        classes = self._references.classes_called(name)
        if not classes:
            return Classes([]) if is_type else NOT_TOLD
        if len(classes) == 1:
            return Classes(classes)
        owners = [node for each in by for owner in (each, self._owner_of(each)) if owner is not None for node in self._same_class(owner)]
        named = {id(edge.child) for node in owners for part in (node, *self._members_of(node)) for edge in self._references.edges_from(part)}
        linked = [each for each in classes if id(each) in named]
        return Classes(linked) if len(linked) == 1 else NOT_TOLD

    def _linked(self, document: Path, link: str) -> "Classes":
        """The class whose card link, written in document, leads to."""
        heading = next((found.leads_to for found in self._headings.links_in(document, link)), None)
        return self._carded(*heading) if heading is not None else NOT_TOLD

    def _carded(self, document: Path, heading: int) -> "Classes":
        nodes = self._references.nodes_carded_at(self._references.relative(document), heading) if heading else []
        return Classes([node for each in nodes for node in self._same_class(each)][:1]) if nodes else NOT_TOLD

    ## the graph

    def _document_of(self, node: "Node") -> "Path | None":
        place = node.places.get("markdown")
        return self._references.file_at(place.file) if place is not None else None

    def _same_class(self, node: "Node") -> "list[Node]":
        """node, and the class of the code or of a card that it is as another practice's node; the class first."""
        return [*self._references.classes_it_is(node), node]

    def _members_of(self, declared: "Node") -> "list[Node]":
        return [edge.child for each in self._same_class(declared) for edge in self._references.edges_from(each) if edge.child.type in _MEMBERS]

    def _owner_of(self, node: "Node") -> "Node | None":
        while node is not None and node.type in (*_MEMBERS, "Parameter"):
            node = node.practice.reading.in_graph.edge_index.direct_parent(node)
        return node

    ## a graph opened by names

    def _read_for(self, calls: "list[CardCall]") -> None:
        """Have a graph opened by names read the documents the calls are written in and those they link to, with the code
        of the classes these card, so each call's class is known as on a graph that has read every file."""
        if not calls or not self._references.is_opened_by_names:
            return
        headed = {(call.document, call.heading) for call in calls}
        for document, _heading in list(headed):
            for text in self._references.document_lines(document):
                headed |= {link.leads_to for link in self._headings.links_in(document, text) if link.leads_to is not None}
        self._references.cards_read(headed)


class Classes:
    """The classes an object of a card's call may be of: none of the project's when empty; ``are_not_told`` when nothing
    says them, and ``is_collection`` when the object holds several of them."""

    def __init__(self, nodes: "list[Node]", is_collection: bool = False, are_not_told: bool = False) -> None:
        self.nodes = nodes
        self.is_collection = is_collection
        self.are_not_told = are_not_told


NOT_TOLD = Classes([], are_not_told=True)


def _name_of(part: str) -> str:
    return part.partition("(")[0]


def _is_outside_brackets(text: str) -> bool:
    return text.count("(") == text.count(")")


def _receiver_of(text: str) -> "list[str] | None":
    """The parts of the chain text ends with, first to last, each a link, a name or a call; none for another."""
    parts: list[str] = []
    end = len(text)
    while True:
        link = _LINK.search(text[:end]) if text[:end].endswith(")") else None
        # A link is found from its last bracket, so a call's own arguments are not taken for one.
        opened = _opening(text, end) if text[:end].endswith(")") else end
        if opened is None:
            return None
        if link is not None and text[opened - 1 : opened] == "]":
            start = text.rfind("[", 0, opened)
            parts.append(text[start:end])
        else:
            word = _WORD.search(text[:opened])
            if word is None:
                return None
            start = word.start()
            parts.append(text[start:end])
        if text[start - 1 : start] != ".":
            return parts[::-1]
        end = start - 1


def _opening(text: str, end: int) -> int | None:
    """Where the bracket that closes just before end opens."""
    depth = 0
    for at in range(end - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(text[at], 0)
        if depth == 0:
            return at
    return None
