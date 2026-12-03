"""The class cards the story explorer's steps open, read from the knowledge graph: each class a step ``names`` through a
linked domain term (``++[cart](../domain/domain-model.md#cart-entity)++``), keeping the term the link writes, and each
class that owns an operation the step ``invokes``, so a class the code calls without a linked term shows too. A card
holds the class's language (its ``description`` fact) apart from its members (the class's ``participants``, or the
members a DDD building block ``owns``), gathered by the concept node of the class that ``groups`` each, and the other
classes it depends on
or associates with, so a reader opens an associated class from inside the box as from a step. The explorer shows the
card in a class box docked below the story explorer when a reader clicks the term in a step."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Dict, Iterable, List, Optional

from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.term_links import NAMED_TERMS

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

# The edges a class records to its members: a Clean Engineering class's participants, a DDD building block's own.
MEMBER_EDGES = ("participants", "owns")
# The edge a class records to each of its concepts, and the edge a concept records to each member that serves it.
CONCEPT_EDGE = "concepts"
GROUPED_EDGE = "groups"
# The edges a class records to the other classes it works with, whose cards its box links.
ASSOCIATION_EDGES = ("dependsOn", "associates")
# A member written in a markdown model writes the lines set in under it as part of it; a member in code is its line.
_MARKDOWN = ".md"
_TAB_AS_SPACES = "    "


@dataclass(frozen=True)
class ClassCard:
    """A class as the explorer's class box shows it: its name with « » around its stereotypes; its language, its
    definition and the terms it owns; its members, one section for each concept they serve, each member's line (``x``)
    with the lines set in under it (``d``); and each other class it names, by each spelling its text writes, with the
    key of that class's card."""

    title: str
    language: str
    sections: List[Dict[str, object]]
    links: Dict[str, str] = field(default_factory=dict)

    def shown(self) -> Dict[str, object]:
        """The card as the explorer's data holds it."""
        return {"title": self.title, "language": self.language, "sections": self.sections, "links": dict(self.links)}

    @property
    def text(self) -> str:
        """Its language and every member's lines, where the other classes it names are found."""
        members = [f"{member['x']}\n{member['d']}" for section in self.sections for member in section["m"]]
        return "\n".join([self.language, *members])


class ClassCards:
    """The class card each term the steps name a class by opens, by the key the explorer names it with (the class
    node's id), and the card of each class a card's class depends on or associates with, so a class a box names opens
    its own box. A term that names more than one class opens the one it names most often. Each file a member is written
    in is read once, for the member's line."""

    def __init__(self, graph: Optional[Graph] = None) -> None:
        """Cards of the classes on graph; none without a graph."""
        self._graph = graph
        self._named: Dict[str, Counter] = {}
        self._classes: Dict[str, Node] = {}
        self._lines: Dict[Path, List[str]] = {}

    def read(self, steps: Iterable[Node]) -> "ClassCards":
        """Take each class steps name or invoke, and the classes each of those works with; these cards."""
        for step in steps:
            for term, named in self._terms_of(step):
                self._named.setdefault(term, Counter())[self.key_of(named)] += 1
                self._take(named)
        for held in list(self._classes.values()):
            for other in self._associated(held):
                self._take(other)
        return self

    def key_of(self, class_node: Node) -> str:
        return class_node.node_id

    def classes(self) -> List[Node]:
        """The class of every card, in the order each was first taken."""
        return list(self._classes.values())

    def terms_in(self, text: str) -> Dict[str, str]:
        """Each term a step names a class by that text says as a whole word, longest first, with the key of the card it
        opens: a term linked once is a term wherever a step says it, as a reader knows it once it is defined."""
        if not self._named:
            return {}
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(term) for term in sorted(self._named, key=len, reverse=True)) + r")(?!\w)")
        return {found.group(0): self._named[found.group(0)].most_common(1)[0][0] for found in pattern.finditer(text)}

    def shown(self) -> Dict[str, Dict[str, object]]:
        """Each card a term or a card opens, by its key, once, as the explorer's data holds them."""
        cards = {key: self._card_of(node) for key, node in self._classes.items()}
        return {key: self._linked(key, cards).shown() for key in sorted(cards)}

    def _terms_of(self, step: Node) -> List[tuple]:
        """Each term step names a class by, with the class: each term its ``names`` edges keep, and the name of the class
        that owns each operation or property it invokes."""
        if self._graph is None:
            return []
        found = [(term, edge.child) for edge in self._graph.edges.from_parent("names", step) for term in edge.facts.get(NAMED_TERMS, [])]
        for edge in self._graph.edges.from_parent("invokes", step):
            owner = self._class_of(edge.child)
            if owner is not None:
                found.append((owner.name, owner))
        return found

    def _class_of(self, member: Node) -> Optional[Node]:
        """The class that holds member: the nearest node above it of a type its practice reads as a class."""
        above = self._graph.edges.direct_parent(member)
        while above is not None and above.type not in above.practice.reading.class_types:
            above = self._graph.edges.direct_parent(above)
        return above

    def _take(self, class_node: Node) -> None:
        self._classes.setdefault(self.key_of(class_node), class_node)

    def _associated(self, class_node: Node) -> List[Node]:
        return [edge.child for kind in ASSOCIATION_EDGES for edge in self._graph.edges.from_parent(kind, class_node)
                if edge.child.type in edge.child.practice.reading.class_types]

    def _card_of(self, class_node: Node) -> ClassCard:
        stereotypes = "".join(f" «{stereotype}»" for stereotype in class_node.get_fact("stereotypes") or [])
        language = _shown(str(class_node.get_fact("description") or "").split("\n"))
        return ClassCard(f"{class_node.name}{stereotypes}", language, self._sections(class_node))

    def _linked(self, key: str, cards: Dict[str, ClassCard]) -> ClassCard:
        """The card of key, linking each class its class works with that has a card, in each spelling its text writes
        the class's name, in any case, as a whole word."""
        card = cards[key]
        others = {other.name.casefold(): self.key_of(other) for other in self._associated(self._classes[key]) if self.key_of(other) in cards}
        if not others:
            return card
        pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(name) for name in sorted(others, key=len, reverse=True)) + r")(?!\w)", re.IGNORECASE)
        links = {found.group(1): others[found.group(1).casefold()] for found in pattern.finditer(card.text)}
        return ClassCard(card.title, card.language, card.sections, links)

    def _sections(self, class_node: Node) -> List[Dict[str, object]]:
        """Its members in the order its source writes them, one section for each run of members that serve one
        concept the class's concept nodes group; members that serve none sit in a section with no name."""
        edges = self._graph.edges
        members = [edge.child for kind in MEMBER_EDGES for edge in edges.from_parent(kind, class_node)
                   if edge.child.type not in edge.child.practice.reading.class_types]
        members.sort(key=lambda member: member.source.start_line if member.source is not None else 0)
        serves = {id(grouped.child): edge.child.name for edge in edges.from_parent(CONCEPT_EDGE, class_node)
                  for grouped in edges.from_parent(GROUPED_EDGE, edge.child)}
        sections: List[Dict[str, object]] = []
        for member in members:
            concept = serves.get(id(member), "")
            if not sections or sections[-1]["n"] != concept:
                sections.append({"n": concept, "m": []})
            sections[-1]["m"].append(self._member(member))
        return sections

    def _member(self, member: Node) -> Dict[str, str]:
        """A member as the box shows it: its line, and, in a markdown model, the lines set in under it."""
        lines = self._file_lines(member)
        start = member.source.start_line if member.source is not None else 0
        if not 0 < start <= len(lines):
            return {"x": member.name, "d": ""}
        set_in: List[str] = []
        if member.source.file.endswith(_MARKDOWN):
            for line in lines[start:]:
                if not line.strip() or not line[:1].isspace():
                    break
                set_in.append(line)
        return {"x": _shown([lines[start - 1].strip()]), "d": _shown(set_in)}

    def _file_lines(self, member: Node) -> List[str]:
        if member.source is None or not member.source.file:
            return []
        path = (Path(member.practice.reading.in_graph.source_root) / member.source.file).resolve()
        if path not in self._lines:
            self._lines[path] = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        return self._lines[path]


def _shown(lines: List[str]) -> str:
    """lines as a reader says them (``plain_words``: no bold, italic or link marks), tabs as spaces."""
    return "\n".join(plain_words(line).replace("\t", _TAB_AS_SPACES) for line in lines).strip("\n")
