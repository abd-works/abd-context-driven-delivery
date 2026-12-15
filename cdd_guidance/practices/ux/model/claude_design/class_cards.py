"""The class cards the story explorer's steps open, read from the knowledge graph: each class a step ``names`` through a
linked domain term (``++[cart](../domain/domain-model.md#cart-entity)++``), keeping the term the link writes, and each
class that owns an operation the step ``invokes``, so a class the code calls without a linked term shows too. A card
holds the class's language (its ``description`` fact) apart from its members (the class's ``participants``, or the
members a DDD building block ``owns``), gathered by the concept node of the class that ``groups`` each; a member links
the class its own type edge (``hasType``, ``returnType``) names, so a reader opens that class from inside the box as
from a step, and never a class its words only say. The explorer shows the
card in a class box docked below the story explorer when a reader clicks the term in a step."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import TYPE_CHECKING, Dict, Iterable, List, Optional, Tuple

from cdd_guidance.practices.stories.model.markdown.markup import plain_words
from cdd_guidance.practices.stories.model.term_links import NAMED_TERMS

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

# The edges a class records to its members: a Clean Engineering class's participants, a DDD building block's own.
MEMBER_EDGES = ("participants", "owns")
# The edge a class records to each of its concepts, and the edge a concept records to each member that serves it.
CONCEPT_EDGE = "concepts"
GROUPED_EDGE = "groups"
# The edges a class records to the other classes it works with, whose cards open from its box.
ASSOCIATION_EDGES = ("dependsOn", "associates")
# The edges a member records to the class its type names: a property's type, an operation's return type.
MEMBER_TYPE_EDGES = ("hasType", "returnType")
# The edges a step or an example records to the members it uses: an operation it calls, a property it reads.
USED_EDGES = ("invokes", "retrievedUsing")
# A member written in a markdown model shows the lines set in under it as part of it; a member in code shows its line.
_MARKDOWN = ".md"
# The headings a class model template writes in a class's description, which the class box shows as two sections.
_SUMMARY_HEADING = "**Summary**"
_LANGUAGE_HEADING = "**Language**"
# A bullet that opens with a bold topic (``- **Lines.** The Cart adds …``): its topic and the words after it.
_BULLET_TOPIC = re.compile(r"^-\s+\*\*(.+?)\*\*\s*(.*)$")
_TAB_AS_SPACES = "    "


@dataclass(frozen=True)
class ClassCard:
    """A class as the explorer's class box shows it: its name with « » around its stereotypes; its language, its
    definition and the terms it owns; its members, one section for each concept they serve, each member's node id
    (``id``), its line (``x``) with the lines set in under it (``d``), and each class its own type edges name, by the
    class's name with the key of that class's card (``l``)."""

    title: str
    summary: str
    language: str
    sections: List[Dict[str, object]]

    def shown(self) -> Dict[str, object]:
        """The card as the explorer's data holds it."""
        return {"title": self.title, "summary": self.summary, "language": self.language, "sections": self.sections}


class ClassCards:
    """The class card each linked term of a step opens, by the key the explorer names it with (the class node's id),
    and the card of each class a card's class depends on or associates with, and so on along the chain, so a class a
    box names opens its own box. A term opens the class its own step's edge names, never a class found by its words.
    It reads no file: each member shows the lines its node keeps."""

    def __init__(self, graph: Optional[Graph] = None) -> None:
        """Cards of the classes on graph; none without a graph."""
        self._graph = graph
        self._classes: Dict[str, Node] = {}

    def read(self, steps: Iterable[Node]) -> "ClassCards":
        """Take each class steps name or invoke, and every class reached from those along their associations, however
        many classes away, so each class a box names opens a box of its own; these cards."""
        for step in steps:
            for _, named in self._terms_of(step):
                self._take(named)
        reached = list(self._classes.values())
        while reached:
            for other in self._associated(reached.pop()):
                if self.key_of(other) not in self._classes:
                    self._take(other)
                    reached.append(other)
        return self

    def key_of(self, class_node: Node) -> str:
        return class_node.node_id

    def classes(self) -> List[Node]:
        """The class of every card, in the order each was first taken."""
        return list(self._classes.values())

    def links_of(self, step: Node) -> List[List[str]]:
        """Each term step links to a class, with the key of the card its own edge names, in the order the step's edges
        keep them: a term opens the class its own link points to, so one word linked to Cart in one step and to Line in
        another opens each step's own class, and a word a step says with no link opens none."""
        return [[term, self.key_of(named)] for term, named in self._terms_of(step)]

    def used_by(self, node: Node) -> List[str]:
        """The node ids of the members node's own edges reach: each operation a step ``invokes`` and each property a step
        or an example is ``retrievedUsing``, once each, in the order its edges keep them; a box filtered to its scope
        shows these, never a member found by its name in a step's words."""
        if self._graph is None or node.practice is None:
            return []
        reached = [edge.child.node_id for kind in USED_EDGES for edge in self._graph.edges.from_parent(kind, node)]
        return list(dict.fromkeys(reached))

    def shown(self) -> Dict[str, Dict[str, object]]:
        """Each card a term or a card opens, by its key, once, as the explorer's data holds them."""
        return {key: self._card_of(self._classes[key]).shown() for key in sorted(self._classes)}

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
        """The classes class_node works with (its association edges) and the classes its members' types name."""
        found = [edge.child for kind in ASSOCIATION_EDGES for edge in self._graph.edges.from_parent(kind, class_node)]
        found += [typed for member in self._members(class_node) for typed in self._typed(member)]
        return [other for other in found if other.type in other.practice.reading.class_types]

    def _typed(self, member: Node) -> List[Node]:
        """The classes member's own type edges name, each once, leaving out anything that is not a class."""
        named = [edge.child for kind in MEMBER_TYPE_EDGES for edge in self._graph.edges.from_parent(kind, member)]
        return list({id(other): other for other in named if other.type in other.practice.reading.class_types}.values())

    def _card_of(self, class_node: Node) -> ClassCard:
        stereotypes = "".join(f" «{stereotype}»" for stereotype in class_node.get_fact("stereotypes") or [])
        summary, language = _summary_and_language(str(class_node.get_fact("description") or "").split("\n"))
        return ClassCard(f"{class_node.name}{stereotypes}", _card_lines(summary), _card_lines(language), self._sections(class_node))

    def _sections(self, class_node: Node) -> List[Dict[str, object]]:
        """Its members in the order its source writes them, one section for each run of members that serve one
        concept the class's concept nodes group; members that serve none sit in a section with no name."""
        edges = self._graph.edges
        members = self._members(class_node)
        serves = {id(grouped.child): edge.child.name for edge in edges.from_parent(CONCEPT_EDGE, class_node)
                  for grouped in edges.from_parent(GROUPED_EDGE, edge.child)}
        sections: List[Dict[str, object]] = []
        for member in members:
            concept = serves.get(id(member), "")
            if not sections or sections[-1]["n"] != concept:
                sections.append({"n": concept, "m": []})
            sections[-1]["m"].append(self._member(member))
        return sections

    def _members(self, class_node: Node) -> List[Node]:
        """The members class_node holds, in the order its source writes them."""
        members = [edge.child for kind in MEMBER_EDGES for edge in self._graph.edges.from_parent(kind, class_node)
                   if edge.child.type not in edge.child.practice.reading.class_types]
        return sorted(members, key=lambda member: member.source.start_line if member.source is not None else 0)

    def _member(self, member: Node) -> Dict[str, object]:
        """A member as the box shows it: its node's id; the line its class card writes for it (its ``card_line``
        fact), and, in a markdown model, the calls and notes set in under it (``card_notes``), its name for a member that
        keeps no line; and each class its own type edges name, by the class's name with its card's key, which the box
        links in its line. A class its line only says, with no edge of the member's naming it, is left unlinked."""
        line = member.get_fact("card_line")
        written_in_markdown = member.source is not None and member.source.file.endswith(_MARKDOWN)
        set_in = list(member.get_fact("card_notes") or []) if line and written_in_markdown else []
        shown: Dict[str, object] = {"id": member.node_id, "x": _shown([str(line)]) if line else member.name, "d": _shown(set_in)}
        links = [[typed.name, self.key_of(typed)] for typed in self._typed(member)]
        if links:
            shown["l"] = links
        return shown


def _summary_and_language(lines: List[str]) -> Tuple[List[str], List[str]]:
    """A class's description as its summary and its language. A description written from the class model template
    heads its parts **Summary** and **Language**: the summary is every line above the Language heading (what the class is,
    its summary bullets, what it works with), the language every line below it. A description with no Language heading
    is all language, and holds no summary unless it heads one."""
    bare = [line.strip() for line in lines]
    summary_heading = bare.index(_SUMMARY_HEADING) if _SUMMARY_HEADING in bare else -1
    if _LANGUAGE_HEADING not in bare:
        if summary_heading < 0:
            return [], lines
        return [line for at, line in enumerate(lines) if at != summary_heading], []
    language_heading = bare.index(_LANGUAGE_HEADING)
    summary = [line for at, line in enumerate(lines[:language_heading]) if at != summary_heading]
    return summary, lines[language_heading + 1:]


def _card_lines(lines: List[str]) -> str:
    """lines as the class box shows them, a paragraph or a bullet to a line: a bullet keeps its ``- `` and the bold
    topic it opens with (``- **Lines.** …``), which the box sets apart; every other mark is dropped, as ``_shown`` does."""
    shown = []
    for line in lines:
        topic = _BULLET_TOPIC.match(line.strip())
        shown.append(f"- **{plain_words(topic.group(1))}** {_shown([topic.group(2)])}".rstrip() if topic else _shown([line]))
    return "\n".join(line for line in shown if line.strip())


def _shown(lines: List[str]) -> str:
    """lines as a reader says them (``plain_words``: no bold, italic or link marks), tabs as spaces."""
    return "\n".join(plain_words(line).replace("\t", _TAB_AS_SPACES) for line in lines).strip("\n")
