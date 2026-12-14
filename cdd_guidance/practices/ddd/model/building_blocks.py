"""DDD's building blocks — Clean Engineering subtypes (schema ``is: class|property``).

Entity, ValueObject, Repository, and their peers subclass *OoadClass* through *DomainClass*; DomainEvent and
InvariantObject subclass *Property*. A building block is also a card every DDD format reads and writes: the class with
its stereotypes, its members, and the invariants it lists. Each format writes the card in its own notation (a markdown
`####` section, a sketch fence, a class drawing), so the card's fields and what it does live here, on the block itself.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.agent_tools import agent_tool, agent_toolset
from harness.graph.edit_write import EditWrite
from harness.graph.heading_node_lines import HeadingNodeLines
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_names import NodeNames
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten, PersistentNode, persisted
from harness.markdown.format import Format
from harness.markdown.markdown import heading_anchor
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import Operation
from cdd_guidance.practices.clean_engineering.model import Property
from cdd_guidance.practices.clean_engineering.model import marks_in
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS, TacticalClass, kind_named_by, plain_class_name

if TYPE_CHECKING:
    from collections.abc import Callable

    from cdd_guidance.practices.ddd.reading.graph_reading import DescribedSections
    from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContextMap
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Node
    from harness.graph.location import Location
    from harness.graph.node_lines import NodeLines
    from harness.guidance.guidance import PracticeGuidance

# The facts of a building block its declaration in code writes too, which the class Clean Engineering read there holds.
# The order a card writes the stereotypes it knows, before any other.
_ORDER = ("Aggregate Root", "Entity", "Value Object", "Repository")


def plain_name(text: str) -> str:
    """A name as a DDD document writes it: without bold or code marks, and before a `|`, which names an owner."""
    name = text.replace("**", "").replace("`", "").strip()
    return name.split("|", 1)[0].strip()


def member_name(text: str) -> str:
    """A member line's name: every word it holds, the choices after a `|` included, since only a heading's `|` names
    an owner."""
    return text.replace("**", "").replace("`", "").strip()


def owner_from(heading: str) -> str:
    """The owner a context heading names after its `|`; none for a heading with no `|`."""
    return heading.split("|", 1)[1].strip() if "|" in heading else ""


def ordered_stereotypes(found: list[str]) -> list[str]:
    """The stereotypes a card writes: those it knows in their order, then the rest as found."""
    known = [item for item in _ORDER if any(item.lower() == mark.lower() for mark in found)]
    return known + [item for item in found if item.lower() not in {mark.lower() for mark in known}]


def called_class(callee: str) -> str:
    """The class a call names before its operation: `BookRepository` of `BookRepository.load(bookId)`; none for a call
    that names only an operation."""
    named = callee.strip().partition(".")[0].partition("(")[0].strip()
    return named if named[:1].isupper() else ""


class DomainNode(PersistentNode):
    """A node of the DDD model. Most also subclass a Clean Engineering node, and the DDD practice registers itself on
    this class, so each is a node of the DDD practice's graph."""

    # The edits its tools make on the document that describes the domain as a whole (``document_edited``).
    document_edits: frozenset[str] = frozenset()

    def document_edited(self, operation: str, edit: "Callable[[DescribedSections, int], None]", taken: "Callable[[], None] | None" = None) -> "DomainNode":
        """Make operation by edit, a change of what the document that describes this node writes, given the sections it
        writes and the line this node's heading is on, and have the knowledge graph hold what the document then says
        (``DddReading.document_edited``), which first takes what only the edit knows, such as the new parent of a node
        moved (taken); answer the node. One DDD edit may change several sections, such as an event
        its aggregate emits, another reacts to and the event map lists, so the document is rendered before and after
        the edit and only the lines it changed are written. A node no document describes, or a document whose changed
        line cannot be found, refuses operation (*OwnLinesNotWritten*)."""
        node = self._graph_node
        reading = node.practice.reading
        place = reading.document_place(node)
        if place is None or not reading.document_edited(node, place.file, lambda sections: edit(sections, place.line), taken):
            raise OwnLinesNotWritten(self, operation)
        return self

    def removed(self) -> "DomainNode":
        """Take this node out of its file and off the knowledge graph as any node is, then have the graph hold what the
        document it was described in says now, such as the mappings that joined what is gone."""
        reading = self._graph_node.practice.reading
        place = reading.document_place(self._graph_node)
        super().removed()
        if place is not None and place.file == self.change_file:
            reading.sections_read_again(place.file)
        return self

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a DDD node: an edit of the whole document is written there as it is made, whichever
        file its tools named the node by, drawn again in each drawing, and written in no code, which declares no
        mapping, event or aggregate of its own; any other edit as its kind writes it."""
        if edit not in self.document_edits:
            return super().writes_edit_in(format, edit)
        if format in DRAWN_FORMATS:
            return EditWrite.DRAWN_AGAIN
        return EditWrite.OWN_LINES if format == self.lines_format == "markdown" else EditWrite.NOTHING


class InvariantObject(DomainNode, Property):
    """A property that changes with its entity. Stereotype is invariant."""

    _semantic_type_name = "InvariantObject"

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, kwargs.get("type_hint", ""))
        self.description = kwargs.get("description", "")
        self.stereotype = "invariant"


class NoBuildingBlockNamed(LookupError):
    """A new DDD class whose stereotypes name no building block: every DDD class carries one, such as `Value Object`."""

    def __init__(self, name: str, stereotypes: list[str]) -> None:
        super().__init__(f"{name} is not made: its stereotypes {stereotypes} name no DDD building block")
        self.name = name
        self.stereotypes = stereotypes


@agent_toolset
class DomainClass(DomainNode, OoadClass):
    """A class of the DDD model: a Clean Engineering class that is one of the domain's building blocks, made with its
    name, its order, and its intent. It holds its *TacticalClass*, the one reading of which building block its
    stereotypes make it, and it is the card every format writes for it: its stereotypes, its members, the invariants
    it lists, and whether the document writes its repository inside its root's card. A class whose stereotypes name
    no building block is a plain *DomainClass*."""

    # Whether its aggregate made it the root, which a card marked <<Aggregate Root>> is already.
    _made_root = False
    # A tool OoadClass declares, such as move_before, loads the other class it names as a building block, from the DDD
    # graph, where the block it acts on is.
    stands_in_for = (OoadClass,)
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``): it is each of the
    # domain's building blocks, and a domain event is one of its properties, renamed through its member tools.
    schema_types = ("entityRoot", "entity", "valueObject", "repository", "domainService", "factory", "specification")
    part_types = ("domainEvent",)
    fact_tools = {"domainEvent.name": "rename_member"}
    facts_not_edited = {}

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, intent=kwargs.get("intent", ""))
        self.tactical = TacticalClass(self)
        # A repository the document writes inside its root's card, under a `**Name** «Repository»` line, rather than
        # under a `####` heading of its own. Every drawing draws a repository inside its root's card either way.
        self.written_in_root = False
        # Whether the document writes the ``----`` that opens a card's operations when the card has none, as a person
        # may; the template writes none under a value object's properties, and a drawing shows none.
        self.divides_no_operations = False

    @classmethod
    def loads_type(cls, node_type: str) -> bool:
        """A DDD class's tools name the node of any building block, its type the kind its stereotypes make it."""
        return node_type in BUILDING_BLOCK_KINDS

    @classmethod
    def from_graph_node(cls, node: "Node", practice: "PracticeGuidance", file: str = "") -> "DomainClass":
        """The class standing on node, a building block of the knowledge graph written in file, by default the file it
        was read from, whose card's heading its edits write."""
        loaded = DomainClass(node.name, 1).standing_on(node)
        loaded._loaded_from = file or node.source.file
        return loaded

    @classmethod
    def kind_written_by(cls, adapter: type) -> type:
        """The class a format writes a building block as: the card itself in the DDD documents and drawings, which
        write each block as its card; the class a code format's model declares in code."""
        return super().kind_written_by(adapter) if issubclass(adapter, CleanEngineeringModel) else cls

    def span_lines(self, texts: "FileTexts", place: "Location | None") -> "HeadingNodeLines | None":
        """Its `####` card in the DDD document: its heading and the lines under it up to the next heading, at place,
        else where it is read from; none for a repository written inside its root's card."""
        return None if self.written_in_root else HeadingNodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: type) -> "DomainClass | None":
        """The block its card, lines, writes, as adapter, the class of a DDD format's adapter, reads one card
        (``BoundedContextMap.card_read``); none when the lines write no card."""
        return adapter().card_read(lines)

    def span_render(self, read: "DomainClass") -> list[str]:
        """read's card as the DDD document's adapter writes one (``BoundedContextMap.card_rendered``)."""
        return self._document_adapter().card_rendered(read)

    def _document_adapter(self) -> "BoundedContextMap":
        """The adapter of the DDD document, the format that writes a building block as its card."""
        return self._graph_node.practice.formats.adapter_class("markdown")()

    def described(self, description: str) -> "DomainClass":
        """Write description as what the building block is, under its card's heading, for the base class's
        ``edit_description`` tool: its card rendered again by the markdown format's adapter, and answer it
        (``PersistentNode.rendered``). Code writes no description of a building block, so a code file keeps its lines."""
        return self.rendered("edit_description", description=description)

    def member_of(self, declaration: str) -> "Property | Operation":
        """The member declaration writes as a member line of its card, for the base class's ``new_member`` tool: the
        card notation of a Clean Engineering class, which a DDD card writes its members in (``member_declared``)."""
        return member_declared(declaration)

    @mcp
    @agent_tool
    @persisted
    def new_class_after(self, name: str, stereotypes: list[str], description: str = "") -> "Node":
        """Add a building block called name, the kind its stereotypes name, such as `Value Object` or `Entity`, with
        description as what it is, just after this block's card under the same aggregate: its card rendered as the DDD
        document writes one (``BoundedContextMap.card_rendered``), and the knowledge graph takes it as a read of the card gives it; answer it
        (``PersistentNode.put_after``). Stereotypes that name no building block are refused before any line is written
        (*NoBuildingBlockNamed*), since every DDD class carries one."""
        card = DomainClass.from_stereotypes(name, stereotypes, building_block=True)
        card.intent = description.strip()
        return self.put_after(self._document_adapter().card_rendered(card))

    def renamed_on_own_lines(self, lines: "NodeLines", name: str) -> None:
        """Write name as the building block's name on lines, its own lines in one of its files: the block rendered
        again with the new name by the adapter of the format that writes that file, its card in a DDD document or its
        declaration in code (``_span_rendered``), every line the rename does not change as it was. The class code
        declares it as, found by its `isA` link, is called name too, as a read of the renamed code calls it; and on a
        card, each card whose members are typed by the block names it name too (``_references_renamed_on_cards``)."""
        format = self._format_of(lines)
        if not self._span_rendered(format, lines.place, "rename", {"name": name}):
            raise OwnLinesNotWritten(self, "rename")
        declared = self._declared_class
        if declared is not None:
            NodeNames(declared.practice.reading.in_graph).call(declared, name)
        if format == "markdown":
            self._references_renamed_on_cards(name)

    def _format_of(self, lines: "NodeLines") -> str:
        """The format that writes lines' file: the format of the block's place there, or its own file's."""
        node = self._graph_node
        file = lines.place.file if lines.place is not None else node.source.file
        return next((format for format, at in node.places.items() if at.file == file), self.lines_format)

    def _references_renamed_on_cards(self, name: str) -> None:
        """Have each block whose card types a member by this block, a property's type or an operation's return type, or
        whose operation calls it, as the graph links the member to it (``hasType``, ``returnType``, ``invokes``), name it
        name there: the card rendered again
        through the markdown adapter with the member's type renamed, and the graph's member typed as a read of the card
        now types it (``reference_renamed``)."""
        node = self._graph_node
        index = node.practice.reading.in_graph.edge_index
        typed: dict[int, tuple[Node, list[str]]] = {}
        for edge in (each for each in index.of() if each.child is node and each.kind in _REFERENCES):
            owner = index.direct_parent(edge.parent)
            if owner is not None and owner is not node and "markdown" in owner.places:
                typed.setdefault(id(owner), (owner, []))[1].append(edge.parent.name)
        for owner, members in typed.values():
            place = owner.places["markdown"]
            referring = DomainClass.from_graph_node(owner, owner.practice, place.file)
            arguments = {"members": members, "old": self.name, "name": name}
            if not referring._span_rendered("markdown", referring._own_place, "reference_renamed", arguments):
                raise OwnLinesNotWritten(referring, "reference_renamed")
            referring.span_taken(MovedInGraph(owner.practice.reading.in_graph, owner.source.file), "reference_renamed", arguments)

    def span_edited(self, read: PersistentNode, operation: str, arguments: dict) -> None:
        """Make operation's edit on read, this block as a format's adapter read it from its card or its declaration: what
        it is written under its card's heading, or a member typed by a class renamed (``reference_renamed``); code
        writes no description and takes no member a card declares, so its declaration is left as it was; every other
        edit, its rename and a new member among them, as any class makes it. An edit the block cannot take is refused
        before any line is written (``_refused``)."""
        self._refused(operation)
        if operation == "reference_renamed":
            read.reference_renamed(arguments["members"], arguments["old"], arguments["name"])
        elif operation == "edit_description" and isinstance(read, DomainClass):
            read.intent = arguments["description"].strip()
        elif operation in ("edit_description", "new_member") and not isinstance(read, DomainClass):
            return
        else:
            super().span_edited(read, operation, arguments)

    def reference_renamed(self, members: list[str], old: str, name: str) -> None:
        """Type each of its members named in members by name where its type named the class old, as its card writes it
        once that class is renamed (``_retyped``)."""
        for member in [*self.properties, *self.operations]:
            if member.name in members:
                _retyped(member, old, name)

    def span_taken(self, moved: "MovedInGraph", operation: str, arguments: dict) -> None:
        """Have the knowledge graph take the edit as a read of the block's files gives it. A block read from its card,
        named by it, is read again from the card under its aggregate: its stereotypes make it the kind of block it is,
        which a fact given to the node it was cannot change (``read_again_from_span``). Any other block is given each
        fact the edit sets, or its member taken off or renamed, as any class takes it; a block read from code holds no
        member of its own, since its members are the class's. An edit code declares (``OoadClass.writes_edit_in``) is
        taken by the class Clean Engineering read from the code too, found by the `isA` link the read made between
        them, as that class takes it; and a block read from code becomes the kind the class's stereotypes now name
        (``DddReading.block_retyped``)."""
        self._refused(operation)
        node = self._graph_node
        declared = self._declared_class
        if operation == "reference_renamed":
            index = node.practice.reading.in_graph.edge_index
            for member in (edge.child for edge in index.leaving(node) if edge.child.type in ("Property", "Operation") and edge.child.name in arguments["members"]):
                _retyped(member, arguments["old"], arguments["name"])
                member.forget_rules()
            return
        if self._named_by_its_card:
            self.read_again_from_span(moved)
        elif not (operation in self._members_edits and not self._has_card):
            super().span_taken(moved, operation, arguments)
        if declared is None or operation not in self._declared_edits:
            return
        declared_class = OoadClass.from_graph_node(declared, declared.practice)
        declared_class.span_taken(MovedInGraph(declared.practice.reading.in_graph, declared.source.file), operation, arguments)
        if self._read_from_code:
            node.practice.reading.block_retyped(node, kind_named_by(declared.get_fact("stereotypes") or []))

    # The edits to a member a card holds; a block with no card holds its members on the class code declares it as.
    _members_edits = ("remove_member", "rename_member")
    # The edits the class code declares a block as takes too, as Clean Engineering's class takes them: what a card says
    # of the block alone, its description and a member only a card declares, stays off the class.
    _declared_edits = ("set_stereotypes", "set_bases", "remove_member", "rename_member")

    @property
    def span_is_card(self) -> bool:
        """Whether its own span in the file its tools named it by is its card: a DDD format that writes each card on
        lines of its own, as the domain model document does (``BoundedContextMap.writes_cards_on_own_lines``)."""
        adapter = self._graph_node.practice.formats.adapter_class(self.lines_format)
        return bool(getattr(adapter, "writes_cards_on_own_lines", False))

    @property
    def takes_new_member(self) -> bool:
        """Whether the file its tools named the block by takes a new member: its card only, since a block named by the
        code that declares it is read from that code and cannot be read again from its card."""
        return self.span_is_card

    @property
    def _named_by_its_card(self) -> bool:
        """Whether its tools named the block by the card it is read from, so the graph reads it again from that card."""
        return self._graph_node.source.file == self.change_file and self.span_is_card

    def _refused(self, operation: str) -> None:
        """Refuse operation when the block cannot take it (*OwnLinesNotWritten*): a new member on a block code declares,
        which the graph reads from its code and cannot read again from its card; a description on a block with no
        card, since code writes none."""
        if (operation == "new_member" and self._read_from_code) or (operation == "edit_description" and not self._has_card):
            raise OwnLinesNotWritten(self, operation)

    @property
    def _has_card(self) -> bool:
        """Whether a DDD document writes the block's card, which holds its members as the card declares them."""
        return "markdown" in self._graph_node.places

    @property
    def _declared_class(self) -> "Node | None":
        """The class Clean Engineering read from the code that declares this block, which the read linked the block to
        by an `isA` edge; none for a block no code declares."""
        node = self._graph_node
        return next((edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.kind == "isA"), None)

    @property
    def _read_from_code(self) -> bool:
        """Whether the block was read from the code that declares it, not from a card: its own file's format, the first
        of its places, is code, as ``_has_card`` reads a card from its places."""
        return Format(next(iter(self._graph_node.places), "graph")).is_code

    @staticmethod
    def from_stereotypes(name: str, stereotypes: list[str], building_block: bool = False) -> "DomainClass":
        """An empty card of the building block its stereotypes name; a plain class for none, as a card read from a
        document may be, or, for a building_block a tool makes, refused before any line is written
        (*NoBuildingBlockNamed*)."""
        marks = ordered_stereotypes(stereotypes)
        kind = kind_named_by(marks)
        if kind is None and building_block:
            raise NoBuildingBlockNamed(name, stereotypes)
        card = _BLOCK_OF_KIND.get(kind, DomainClass)(name, 0)
        card.stereotypes = marks
        return card

    @staticmethod
    def from_heading(heading: str) -> "DomainClass":
        """An empty card for `Name <<Stereotype>> …`."""
        return DomainClass.from_stereotypes(plain_class_name(heading), marks_in(heading))

    @staticmethod
    def from_code(oclass: OoadClass) -> "DomainClass":
        """The card a class read from code or a class drawing is: the building block its DDD stereotypes, or its name,
        make it, holding the class's own members, without its constructor, its intent, and the place its
        node gives it."""
        card = DomainClass.from_stereotypes(oclass.name, TacticalClass(oclass).building_block_stereotypes)
        card.sequential_order = oclass.sequential_order
        card.intent = oclass.intent
        card.node_place = oclass.node_place
        card.node_path = oclass.node_path
        card.properties = list(oclass.properties)
        card.operations = [item for item in oclass.operations if not item.is_constructor and item.name != oclass.name]
        return card

    @property
    def is_root(self) -> bool:
        """True when the card is marked <<Aggregate Root>>, or its aggregate made it its root."""
        return self._made_root or self.tactical.kind() == "EntityRoot"

    @is_root.setter
    def is_root(self, value: bool) -> None:
        self._made_root = value

    @property
    def is_repository(self) -> bool:
        return self.tactical.kind() == "Repository"

    @property
    def heading(self) -> str:
        """The card's name and its stereotypes: `Cart <<Aggregate Root>> <<Entity>>`."""
        return f"{self.name} {' '.join(f'<<{item}>>' for item in self.stereotypes)}".rstrip()

    @property
    def plain_properties(self) -> list[Property]:
        """What the class holds — not the events or invariant objects DDD hangs on the same list."""
        return [
            item for item in self.properties
            if isinstance(item, Property) and not isinstance(item, (DomainEvent, InvariantObject))
        ]

    def take_words_from(self, earlier: "DomainClass", drawn_in: dict[str, str]) -> None:
        """Keep the invariants, intent, and member words it has, and take earlier's where it has none, as a card read
        from a drawing takes what the document it is written onto held: where that document writes its repository,
        each property's note and the relationship a drawing shows no arrow for, and each operation's note and calls.
        drawn_in names the card each class of the document is drawn inside, by the class's name, for each class drawn
        inside another's card, as each repository is drawn inside its root's."""
        self.invariants = self.invariants or list(earlier.invariants)
        self.intent = self.intent or earlier.intent
        self.written_in_root = earlier.written_in_root
        self.divides_no_operations = earlier.divides_no_operations
        self._take_property_words(earlier)
        written_operations = {item.name: item for item in earlier.operations}
        for operation in self.operations:
            if operation.name in written_operations:
                self._take_operation_words(written_operations[operation.name], operation, drawn_in)

    def _take_property_words(self, earlier: "DomainClass") -> None:
        """Each property's note where it has none, and the relationship earlier writes for a property of the same type
        that shows none."""
        written_properties = {item.name: item for item in earlier.plain_properties}
        for prop in self.plain_properties:
            written = written_properties.get(prop.name)
            if written is None:
                continue
            prop.description = prop.description or written.description
            if written.type_hint == prop.type_hint and not prop.stereotype:
                prop.stereotype = written.stereotype

    def _take_operation_words(self, earlier: Operation, operation: Operation, drawn_in: dict[str, str]) -> None:
        """The operation's note, and its calls as the document writes them: every call inside the card's aggregate,
        which no arrow shows, each call to another aggregate whose arrow still reaches the card the called class is
        drawn in, then each arrow the document has no call for."""
        operation.description = operation.description or earlier.description
        arrows = {called_class(callee) for callee in operation.callees}
        local = {*self._cards_of_aggregate(), ""}
        kept = [callee for callee in earlier.callees if called_class(callee) in local or _card_of(callee, drawn_in) in arrows]
        written = {_card_of(callee, drawn_in) for callee in kept}
        operation.callees = kept + [callee for callee in operation.callees if called_class(callee) not in written]

    def _cards_of_aggregate(self) -> set[str]:
        """The names of the cards of this card's aggregate; its own alone when it is in none."""
        return {card.name for card in self.parent.classes} if self.parent is not None else {self.name}

    def write_into(self, module: Module, place: list[str]) -> OoadClass:
        """Add this card to module, a module of a Clean Engineering format, as that format's own class: its
        stereotypes, its intent, its members, with the relationships their types name, and the place of its aggregate
        as its module path."""
        written = module.load_class(self)
        written.update_self(self)
        written.sequential_order = len(module.classes) + 1
        written.module_path = list(place)
        written.properties = [written.load_property(item) for item in self.plain_properties]
        written.operations = [written.load_operation(item) for item in self.operations]
        for prop in written.properties:
            prop.arrow.derive()
        module.classes.append(written)
        return written


class Entity(DomainClass):
    """Identity that stays the same when its values change. An entity a document names as an aggregate's root, with the
    member lines under it, reads those lines as its invariant objects."""

    _semantic_type_name = "Entity"
    _belongs = {("InvariantObject", "Entity")}

    def __init__(self, name: str = "", sequential_order: int = 0, member_lines: list[str] | None = None, **kwargs) -> None:
        super().__init__(name, sequential_order, **kwargs)
        self.is_root = False
        self.aggregate = None
        self.invariant_objects = []
        self._member_lines = list(member_lines or [])

    def load_invariant_objects(self) -> None:
        """Read each member line under the root as one of its invariant objects, once."""
        for line in self._member_lines:
            self.invariant_objects.append(InvariantObject(member_name(line), len(self.invariant_objects)))
        self._member_lines = []


class ValueObject(DomainClass):
    """No write operations and no setters: a change makes a new value."""

    _semantic_type_name = "ValueObject"


class Repository(DomainClass):
    """A collection. Operations are any of create, read, update, delete, and search."""

    _semantic_type_name = "Repository"

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, **kwargs)
        self.accesses = None


class DomainService(DomainClass):
    """No state. An operation here is one no domain object can perform."""

    _semantic_type_name = "DomainService"


class DomainEvent(DomainNode, Property):
    """One producer aggregate, one or many consumers, and a subject property."""

    _semantic_type_name = "DomainEvent"

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, kwargs.get("type_hint", ""))
        self.description = kwargs.get("description", "")
        self.producer = None
        self.consumers = []
        self.subject = self._blank_subject()

    def _blank_subject(self) -> Property:
        """The subject property an event starts with: the state of the event, with no fields read yet."""
        subject = Property("subject", 0)
        subject.description = "the state of the event"
        return subject

    def emitted_by(self, producer: "Aggregate") -> None:
        """Become the event producer, an aggregate, emits, starting again from a blank subject."""
        self.producer = producer
        self.subject = self._blank_subject()

    def map_entry(self) -> str:
        """The event as a map's event map lists it, each aggregate a link to its heading and each domain service in
        words: `CartCheckedOut: emitted by [ShoppingCart](#shoppingcart); consumed by [Inventory](#inventory), Receipt`,
        which `BoundedContextMap.wire_events` reads back."""
        producer = _heading_link(self.producer) if self.producer is not None else ""
        consumers = ", ".join(item.name if isinstance(item, DomainService) else _heading_link(item) for item in self.consumers)
        return f"{self.name}: emitted by {producer}; consumed by {consumers}"


# The links from a member of one card to the class it names: its type, its return type, and the calls it makes on it.
_REFERENCES = ("hasType", "returnType", "invokes")


def _retyped(member: "Property | Operation | Node", old: str, new: str) -> None:
    """member, a property or an operation, naming new where it named the class old, as its card writes it once that
    class is renamed: a property's type, an operation's return type and the calls it makes on the class, or the facts
    a saved graph keeps them in."""
    word = re.compile(rf"\b{re.escape(old)}\b")
    if isinstance(member, Property):
        member.type_hint = word.sub(new, member.type_hint)
    elif isinstance(member, Operation):
        member.return_type = word.sub(new, member.return_type or "")
        member.callees = [word.sub(new, callee) for callee in member.callees]
    else:
        member.set_fact("value_type", word.sub(new, str(member.get_fact("value_type") or "")))
        member.set_fact("callees", [word.sub(new, callee) for callee in member.get_fact("callees") or []])


def _card_of(callee: str, drawn_in: dict[str, str]) -> str:
    """The card the class callee calls is drawn in: the card drawn_in names for it, else its own."""
    return drawn_in.get(called_class(callee), called_class(callee))


def _heading_link(aggregate: "Aggregate") -> str:
    """aggregate as a link to its heading in the map that writes it: `[Order](#order)`."""
    return f"[{aggregate.name}](#{heading_anchor(aggregate.name)})"


class Specification(DomainClass):
    _semantic_type_name = "Specification"


class Factory(DomainClass):
    _semantic_type_name = "Factory"


# The class of each building block a card's stereotypes name (`stereotypes.KIND_OF_STEREOTYPE`); a card that names none
# is a plain DomainClass.
_BLOCK_OF_KIND: dict[str | None, type[DomainClass]] = {
    "EntityRoot": Entity,
    "Entity": Entity,
    "ValueObject": ValueObject,
    "Repository": Repository,
    "DomainService": DomainService,
    "Specification": Specification,
    "Factory": Factory,
}
