"""DDD's building blocks — Clean Engineering subtypes (schema ``is: class|property``).

Entity, ValueObject, Repository, and their peers subclass *OoadClass* through *DomainClass*; DomainEvent and
InvariantObject subclass *Property*. A building block is also a card every DDD format reads and writes: the class with
its stereotypes, its members, and the invariants it lists. Each format writes the card in its own notation (a markdown
`####` section, a sketch fence, a class drawing), so the card's fields and what it does live here, on the block itself.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePath
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
from harness.agent_tools import agent_tool, agent_toolset
from harness.installation.data_class import data_field, language_adapter
from harness.graph.edit_write import EditWrite
from harness.graph.file_texts import FileChangedOutside
from harness.graph.files_of_edit import FilesOfEdit
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_links import LINK_EDITS, LinkEdit, LinkNotHeld, LinkText
from harness.graph.node_move import NodeMove
from harness.graph.node_names import NodeNames
from harness.graph.persistent_node import DRAWN_FORMATS, NodeNotReplayable, OwnLinesNotWritten, PersistentNode, PersistentNodeNotFound, persisted
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import Operation
from cdd_guidance.practices.clean_engineering.model import Property
from cdd_guidance.practices.clean_engineering.model import marks_in
from cdd_guidance.practices.clean_engineering.model.class_parts import CONCEPT_EDITS, PART_EDITS
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts, AggregateRuleBroken
from cdd_guidance.practices.ddd.model.block_in_code import BlockClassMove
from cdd_guidance.practices.ddd.model.block_links import BlockLinks, LinkChange, variable_of
from cdd_guidance.practices.ddd.model.code_members import MembersInCode
from cdd_guidance.practices.ddd.model.card_node_lines import CardNodeLines
from cdd_guidance.practices.ddd.model.class_summary import ClassRuleNotFound, ClassSummary
from cdd_guidance.practices.ddd.model.class_in_code import ClassInCode, ClassLinkedInCode, ClassRemovedInCode, ClassRenamedInCode
from cdd_guidance.practices.ddd.model.described_block import DescribedBlock
from cdd_guidance.practices.ddd.model.event_edits import PublishedEvent, refused_when_twice
from cdd_guidance.practices.ddd.model.event_in_code import EventMovedInCode, EventPayloadInCode, EventUnlinkedInCode
from cdd_guidance.practices.ddd.model.event_name import EventName
from cdd_guidance.practices.ddd.model.event_mentions import EventMentions
from cdd_guidance.practices.ddd.model.one_name import is_one_name
from cdd_guidance.practices.ddd.model.persons_words import PersonsWords, retyped
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS, TacticalClass, base_names, kind_named_by, plain_class_name
from cdd_guidance.practices.ddd.model.types_to_import import TypesToImport
from cdd_guidance.practices.ddd.model.unmarked_class import UnmarkedClass
from cdd_guidance.practices.ddd.model.whole_card import WholeCard

if TYPE_CHECKING:
    from collections.abc import Callable

    from cdd_guidance.practices.ddd.reading.graph_reading import DescribedSections
    from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContextMap
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.change_log import NodeChange
    from harness.graph.file_texts import FileTexts
    from harness.graph.graph import Graph, Node
    from harness.graph.location import Location
    from harness.graph.node_lines import NodeLines
    from harness.guidance.guidance import PracticeGuidance

# The facts of a building block its declaration in code writes too, which the class Clean Engineering read there holds.
# The order a card writes the stereotypes it knows, before any other.
_ORDER = ("Aggregate Root", "Entity", "Value Object", "Repository")


def _files_declaring(nodes: "list[Node]") -> list[str]:
    """The file that declares each block and event of nodes."""
    return [each.source.file for each in nodes if each.type in (*BUILDING_BLOCK_KINDS, "DomainEvent") and each.source is not None]


def _is_code(file: str) -> bool:
    """Whether file, named from the practice's root, holds code rather than a document or a drawing."""
    return Format.from_extension(PurePath(file).suffix).is_code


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


class DocumentMove(NodeMove):
    """*DocumentMove* is a DDD node moved under a parent the document it is written in heads, which may keep another
    file as its place, such as a bounded context read from its own `.context/bounded-context.md`: the domain model
    heads it too, and a move made there stays in one file (``DddReading.document_place``)."""

    def _is_written_in(self, node: Node, file: str) -> bool:
        if super()._is_written_in(node, file):
            return True
        place = node.practice.reading.document_place(node)
        return place is not None and place.file == file

    def _line_of(self, node: Node) -> int:
        """The line node is written on in the file the move is made in, its heading in the document when that file
        keeps it only there; 0 when that file does not write it."""
        line = super()._line_of(node)
        if line:
            return line
        place = node.practice.reading.document_place(node)
        return place.line or 0 if place is not None and place.file == self._moved.change_file else 0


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
            raise OwnLinesNotWritten(self, operation, in_the_way=reading.in_the_way(node, place.file, lambda sections: edit(sections, place.line)) if place is not None else "")
        return self

    def edited_with_code(self, operation: str, edit: "Callable[[DescribedSections, int], None]", in_code: ClassInCode, taken: "Callable[[], None] | None" = None) -> None:
        """Make operation by edit in the document that describes this node (``document_edited``) and by in_code in the
        code that declares it; when one of the files cannot be written, each is put back (*FilesOfEdit*). An edit that
        takes its card out, or to another aggregate, takes along every word a person wrote on it (*WholeCard*); each line
        whose words the document says no more is then told (``words_taken_out``)."""
        with self.files_together(in_code.files).or_taken_back():
            reading = self._graph_node.practice.reading
            place = reading.document_place(self._graph_node)
            file = place.file.replace("\\", "/") if place is not None else ""
            words = PersonsWords(reading.lines_of(file)) if file else None
            card = WholeCard(self._graph_node, file) if file and operation in ("remove", "move_under") else None
            if card is not None:
                card.written_plain()
            self.document_edited(operation, edit, taken)
            if card is not None and operation == "move_under":
                card.words_put_back()
            self._words_taken_out = words.told_gone(file, reading.lines_of(file)) if words is not None else []
            in_code.made()

    @contextmanager
    def renamed_among_shared_names(self, name: str) -> Iterator[None]:
        """Run this node's rename to name with each section of its document under the id it has once the node is called
        name, so a node of another aggregate called name already is not let go for it (``DddReading.ids_as_read``);
        a rename that fails gives each its id back."""
        reading = self._graph_node.practice.reading
        place = reading.document_place(self._graph_node)
        if place is None:
            yield
            return
        reading.ids_as_read(place.file, self._graph_node, name)
        try:
            yield
        except Exception:
            reading.ids_as_read(place.file)
            raise

    def files_together(self, others: list[str]) -> FilesOfEdit:
        """The document that describes this node and others, files an edit of it writes too, by their paths from the
        practice's root, kept as they are so an edit that fails partway puts them back (*FilesOfEdit*)."""
        place = self._graph_node.practice.reading.document_place(self._graph_node)
        written = [*([place.file] if place is not None else []), *others]
        return FilesOfEdit(self.persisted_on, [Path(self._source_root) / file for file in written])

    @property
    @data_field
    def words_taken_out(self) -> list[str]:
        """After an edit of a domain event, or of a factory, a specification or a domain service, each line of the document
        whose words of a person's went with what the edit took out, as it was and with the line it was on: what the block
        is, a note on a property, a to-do list, the words on a list's entry, a cell of the event map's Notes, such as
        `.context/domain-model.md line 57: Note from Ana: never split twice.` Empty after an edit that took none out."""
        return self.__dict__.get("_words_taken_out", [])

    @property
    @data_field
    def imports_missing(self) -> list[str]:
        """After an edit that puts a type in TypeScript or Python code no file of the project gives it, each such line,
        with the type to import there for the file to compile, such as `ordering/order/order.ts line 12: nothing gives it Money;
        import it there`. Empty after any other edit."""
        return self.__dict__.get("_imports_missing", [])

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What a person must do for an edit's code to compile, and what they wrote that went with a card taken out, told
        for each edit of a batch too."""
        told = {"imports_missing": self.imports_missing, "words_taken_out": self.words_taken_out}
        return {**super().told_with_answer, **{name: said for name, said in told.items() if said}}

    def persist(self, change: "NodeChange", made: Any, replaying: bool = False) -> Any:
        """Keep change and make it as every node does, then say which types it put in code no file gives it
        (``imports_missing``). A node no practice has read has no code to say it of."""
        if replaying or self._graph_node.practice is None:
            return super().persist(change, made, replaying)
        types = TypesToImport(self._graph_node, change)
        left = self._left_in_code(change)
        answer = super().persist(change, made, replaying)
        edited = self._edited
        if isinstance(edited, DomainNode):
            if left:
                edited._code_left_alone = [*left, *edited.__dict__.get("_code_left_alone", [])]
            # A read of the code the edit wrote may have let its node go, which then no longer knows the path it was at.
            path = change.path_after(change.node_path) if edited is self else edited._graph_node.path
            edited._imports_missing = types.unimported(path) if path else []
        return answer

    def _left_in_code(self, change: "NodeChange") -> list[str]:
        """Each class change, an edit of this node, leaves as it is in code, since nothing marks it (*UnmarkedClass*);
        empty for a node code declares as no class of its own, or an edit that changes no code."""
        return []

    @property
    def _edited(self) -> object:
        """The node its edit changed, as a node of this model: the graph holds a building block and a section as a plain
        node, which told a chat nothing of what the edit left to look at, and an add or a move failed in its answer."""
        added = self._added
        if added is not None and not isinstance(added, PersistentNode):
            file = self.change_file if any(place.file == self.change_file for place in added.places.values()) else added.source.file
            self._added = _kind_loading(added.type).from_graph_node(added, added.practice, file)
        return super()._edited

    def part_at(self, path: str) -> PersistentNode:
        """The node at path written in this node's file (``PersistentNode.part_at``), else the node at path that the
        document describing this node heads (``DddReading.document_place``), such as a bounded context read from its own
        file that an aggregate of the domain model is moved under, or the aggregate a block named by its code is moved
        to."""
        try:
            return super().part_at(path)
        except NodeNotReplayable:
            reading = self._graph_node.practice.reading
            own = reading.document_place(self._graph_node)
            document = own.file if own is not None else self.change_file
            found = next((each for each in reading.in_graph.nodes_at_path(path) if (place := reading.document_place(each)) is not None and place.file == document), None)
            if found is None:
                raise
            return found if isinstance(found, PersistentNode) else type(self).from_graph_node(found, self._graph_node.practice, document)

    def move_checked(self, parent: PersistentNode, before: str = "") -> NodeMove:
        """This node's move under parent, just before the child at the path before, refused when the graph cannot hold
        it (*DocumentMove*)."""
        return DocumentMove(self, parent, before).checked()

    def parent_at(self, path: str) -> PersistentNode:
        """The node at path this one is moved under, its code read first: a graph opened by names holds an
        aggregate no tool named yet without its code (``GraphReads.open_path``), and the class of a block or an event goes there."""
        self._opened_beside(path)
        return super().parent_at(path)

    def _opened_beside(self, path: str) -> None:
        """Have the graph read the code of the node at path, which an edit of this node writes or asks too. The read
        makes each node of the document anew that no code declares, this one among them, so this is then the one the
        graph holds at its path."""
        node = self._graph_node
        own, kind = node.path, node.type
        self.persisted_on.reads.open_path(node.practice.key, path)
        held = [each for each in node.practice.reading.in_graph.nodes_at_path(own) if each.type == kind]
        if held and not any(each is node for each in held):
            self.standing_on(held[0])

    @classmethod
    def moved_to_file(cls, change: "NodeChange", graph: "Graph", file: str) -> tuple[str, str] | None:
        """The code file a block or an event its tools named by its code is in once change moved it under another
        aggregate, whose classes that file declares, and its path there; so the change counts as written there, not as
        one the class was left out of. One named by its card stays in its document."""
        parent = change.arguments.get("parent", "") if change.operation == "move_under" else ""
        if not parent or not _is_code(file):
            return super().moved_to_file(change, graph, file)
        in_graph, path = graph.practices.named(change.practice).reading.in_graph, change.path_after(change.node_path)
        declared = [*_files_declaring(in_graph.nodes_at_path(path)), *(AggregateParts(each).code_file for each in in_graph.nodes_at_path(parent) if each.type == "Aggregate")]
        return next(((code, path) for code in declared if code and _is_code(code)), None)

    def removed(self) -> "DomainNode":
        """Take this node out of its file and off the knowledge graph as any node is, then have the graph hold what the
        document it was described in says now, such as the mappings that joined what is gone."""
        reading = self._graph_node.practice.reading
        place = reading.document_place(self._graph_node)
        under = reading.in_graph.edge_index.direct_children(self._graph_node)
        super().removed()
        # What a card declares under a block code declares is read from the card's file, not from the block's own.
        reading.in_graph.drop([each for each in under if each.source is not None and reading.in_graph.node(each.node_id) is each])
        if place is not None and place.file == self.change_file:
            reading.sections_read_again(place.file)
        return self

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a DDD node: an edit of the whole document is written there as it is made, whichever
        file its tools named the node by, drawn again in each drawing, and written in no code, which declares no
        mapping or aggregate of its own and whose class of an event is written with the document (*ClassInCode*); any
        other edit as its kind writes it. A drawing takes a rename or a removal as it takes any node's, on the cells it
        drew for the node: drawn again alone, the box under its old name stayed beside the new."""
        if edit not in self.document_edits:
            return super().writes_edit_in(format, edit)
        if format in DRAWN_FORMATS:
            return super().writes_edit_in(format, edit) if edit in ("rename", "remove") else EditWrite.DRAWN_AGAIN
        return EditWrite.OWN_LINES if format == self.lines_format == "markdown" else EditWrite.NOTHING


def _kind_loading(node_type: str) -> "type[DomainNode]":
    """The class of the DDD model that stands on a node of node_type: the one nearest to *DomainNode*, as *DomainClass*
    does on every building block."""
    waiting = list(DomainNode.__subclasses__())
    for kind in waiting:
        if kind.loads_type(node_type):
            return kind
        waiting.extend(kind.__subclasses__())
    raise LookupError(f"no class of the DDD model stands on a node of type {node_type}")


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


@language_adapter(language="typescript")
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
    # A responsibility is a bullet of its summary, added and taken off by its responsibility tools and reworded with the
    # summary (edit_description), and the rules that govern it are written under it by the invariant tools, as the
    # block's own rules are at the summary's end.
    part_types = ("responsibility",)
    fact_tools = {"responsibility.name": "edit_description", "responsibility.rules": "new_invariant", "rules": "new_invariant"}
    # An entity's identity is the one of its own properties named for it, `orderId: OrderId`, which set_identity writes.
    facts_not_edited = {
        "identity": "derived: read from the property named for its identity",
        "responsibility.belongsTo": "a responsibility is what one block does, so it is written in that block's summary and never moved to another",
    }
    movable_under = ("Aggregate",)
    document_edits = frozenset({"move_under", "new_class_after"})
    heading_lines_class = CardNodeLines
    tool_details = {
        "link": "An entity or a root associates with an entity, a repository accesses its aggregate's root, a factory creates one root, a specification judges one domain object, and a domain service works on aggregates; each is written as a member's type, on the card and in the code.",
        "unlink": "A repository keeps its root, a factory creates one and a specification judges one, so each of those links is changed with relink, never taken off. An aggregate a domain service's code still uses is refused, naming each line.",
        "relink": "A factory, a specification or a domain service whose code still uses what is taken out is refused, naming each line.",
    }

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, intent=kwargs.get("intent", ""))
        self.tactical = TacticalClass(self)
        # A repository the document writes inside its root's card, under a `**Name** «Repository»` line, rather than
        # under a `####` heading of its own. Every drawing draws a repository inside its root's card either way.
        self.written_in_root = False
        # Whether the document writes the ``----`` that opens a card's operations when the card has none, as a person
        # may; the template writes none under a value object's properties, and a drawing shows none.
        self.divides_no_operations = False
        # Whether the card is written with the constructor's line a person gave it, which no card DDD draws has: one read
        # for an edit of its document, so the edit changes that line with the rest of the card, and writes the rules and
        # calls under each member in the order a person wrote them.
        self.keeps_constructors = False
        # Whether that line stands above the card's ``------``, where a class card writes it, rather than among its
        # operations.
        self.constructor_above = False
        # Whether the card lists the rules of the whole class under **Invariants**, as cards did before a class's summary
        # stated them; an edit of its summary writes them there (*ClassSummary*).
        self.lists_invariants = False

    @classmethod
    def loaded_types(cls) -> tuple[str, ...]:
        """A DDD class's tools name the node of any building block, its type the kind its stereotypes make it."""
        return BUILDING_BLOCK_KINDS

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

    def span_lines(self, texts: "FileTexts", place: "Location | None") -> "CardNodeLines | None":
        """Its card in the DDD document, its `####` heading or the `**Name** «Repository»` line inside its root's card
        with the lines under it (*CardNodeLines*), at place, else where it is read from. In code, its class's
        declaration as the code's language spans it, the decorators that write its stereotypes with it, so a removal
        takes them out with the class."""
        format = Format.from_extension(PurePath(place.file if place is not None else self._graph_node.source.file).suffix).name
        if Format(format).is_code:
            return self._written_by(format).span_lines(texts, place)
        return CardNodeLines(self._graph_node, texts, place)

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
        (``PersistentNode.rendered``). A block its tools named by its code has its class's doc comment written, as any
        class has (``OoadClass.edit_description``)."""
        return self.rendered("edit_description", description=description)

    # The edits a block's members take whole, on its card and in the code that declares it, each made on the block as its
    # format reads it: its links, which property is its identity, and what any class says of its members (*ClassParts*).
    _whole_edits = (*LINK_EDITS, *PART_EDITS, "set_identity")

    def _left_in_code(self, change: "NodeChange") -> list[str]:
        """The class that change leaves as it is, whatever it changes but what the card alone says
        (``_EDITS_OF_CARD_ALONE``) and a move inside the block's aggregate."""
        node = self._graph_node
        if change.operation in _EDITS_OF_CARD_ALONE or node.type not in BUILDING_BLOCK_KINDS:
            return []
        unmarked = UnmarkedClass.of(node)
        stays = unmarked is not None and change.operation == "move_under" and change.arguments.get("parent") == node.practice.reading.in_graph.edge_index.direct_parent(node).path
        return unmarked.told if unmarked is not None and not stays else []

    def _link_edited(self, edit: str, **arguments: str) -> "DomainClass":
        """Make edit, one of the link tools', on the members whose types write the block's links of the relation, once
        it is checked (*LinkEdit*)."""
        node, relation = self._graph_node, arguments["relation"]
        LinkEdit.from_arguments(self, edit, arguments).checked()
        if not self._is_block_link(relation):
            return super()._link_edited(edit, **arguments)
        links = self.link_fields[relation]
        if edit == "link" and LinkText(arguments["target"]).path in [each.path for each in links.led_to(node)]:
            return self
        if not self._is_written_whole:
            return self.rendered(edit, **arguments)
        in_code = ClassLinkedInCode(node, links, self._link_change(edit, arguments))
        self.edited_with_code(edit, lambda sections, line: in_code.made_on(sections.card(line)), in_code)
        self._code_left_alone = in_code.left_alone
        return self

    def _is_block_link(self, relation: str) -> bool:
        """Whether relation is a link the block writes as a member's type (*BlockLinks*), as its kind's ``written:`` block
        in the DDD schema says, rather than one it writes as any class does, such as its dependencies."""
        return isinstance(self.link_fields.get(relation), BlockLinks)

    @property
    def _is_written_whole(self) -> bool:
        """Whether an edit of its name, its links or its place in the model is written on its card and in its code
        together (``edited_with_code``): a factory, a specification or a domain service a document describes. Any other
        block's edit is written in the file its tools named it by, then in each other format."""
        node = self._graph_node
        return node.type in _WRITTEN_WHOLE and node.practice.reading.document_place(node) is not None

    def _link_change(self, operation: str, arguments: dict) -> LinkChange:
        """The classes a link edit takes out of and puts into the block's members' types. What it takes out may be of a
        kind the relation no longer leads to, such as the root a repository kept that is an entity now."""
        links = self.link_fields[arguments["relation"]]
        taken_out, put_in = (LinkText(arguments[name]).path if name else "" for name in LINK_EDITS[operation])
        out = next((each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(taken_out) if each.type in (*BUILDING_BLOCK_KINDS, "Aggregate")), None) if taken_out else None
        into = links.target_of(self, put_in) if put_in else None
        return LinkChange(links.name_of(out) if out is not None else "", links.name_of(into) if into is not None else "")

    @mcp
    @agent_tool
    @persisted
    def set_identity(self, declaration: str) -> "DomainClass":
        """Have this entity or root known by the one property declaration writes, such as `orderId: OrderId`: it is
        written first on the card and in the code, added when the block holds no property of its name, and the property
        that was the identity until now, one called `id` or after the block (`orderId`), is taken off; answer the block.
        A value object is only its values and has none, so it is refused, as is a declaration that writes no property
        (*AggregateRuleBroken*)."""
        if self._graph_node.type not in ("EntityRoot", "Entity"):
            raise AggregateRuleBroken("set_identity", f"{self._graph_node.path} is a {self._graph_node.type_label}, and only an entity has an identity")
        if not isinstance(self.member_of(declaration), Property):
            raise AggregateRuleBroken("set_identity", f"{declaration!r} declares no property, such as `orderId: OrderId`")
        return self.rendered("set_identity", declaration=declaration)

    @mcp
    @agent_tool
    def set_stereotypes(self, stereotypes: list[str]) -> "DomainClass":
        """Mark this block with stereotypes, such as Value Object, in place of the ones it has, which makes it that kind
        of building block on its card and in its code; answer it. An entity or a root is known by exactly one identity
        and a value object by none, so each keeps that once marked (``_identity_kept``): made an entity or a root, a
        block with no identity is given one called after it (`orderLineId: OrderLineId`), and one with several keeps the
        one called after it, else the one typed after it, else its `id`; made a value object, it loses each. Only a
        property called `id`, or called or typed after the block (`orderLineId`, `key: OrderLineId`), counts as its
        identity. An edit that would give its aggregate a second root or repository, or leave it no root, is refused
        before any line is written (*AggregateRuleBroken*). Made again from the change log, it only marks the block: the identity's edits are
        logged as their own."""
        if self.persisted_on.changes.is_making:
            return self._marked(stereotypes)
        kind, path = kind_named_by(stereotypes), self._graph_node.path
        self._kind_let_change(kind)
        marked = self._marked(stereotypes)
        self._identity_kept(path, kind)
        return marked

    @mcp
    @agent_tool
    def new_invariant(self, member: str, text: str) -> "DomainClass":
        """Write text as a business rule, one sentence, where member, a path as the knowledge graph holds it, says: under a
        responsibility of this block's summary, in italics on the next line of its bullet, after the rules it states;
        under the block's own path, in italics at the summary's end, as a rule of the whole block; under a property or an
        operation, as a `//` line under it (``OoadClass.new_invariant``). Answer the block. A responsibility the summary
        does not name, and a rule the place states already, are refused before any line is written
        (*ClassRuleNotFound*, *ClassRuleNotWritten*)."""
        if self._member_held(member) is not None:
            return OoadClass.new_invariant(self, member, text)
        return self._summary_written(self._summary.with_rule(text, self._responsibility_at(member)))

    @mcp
    @agent_tool
    def edit_invariant(self, member: str, invariant: str, text: str) -> "DomainClass":
        """Write text in place of invariant, the words of a rule stated where member, a path as the knowledge graph holds
        it, says: a responsibility of this block's summary, the block itself for a rule of the whole block, or a property
        or an operation (``new_invariant``); answer the block."""
        if self._member_held(member) is not None:
            return OoadClass.edit_invariant(self, member, invariant, text)
        return self._summary_written(self._summary.with_rule_reworded((self._responsibility_at(member), Name(invariant).kebab), text))

    @mcp
    @agent_tool
    def remove_invariant(self, member: str, invariant: str) -> "DomainClass":
        """Take invariant, the words of a rule stated where member, a path as the knowledge graph holds it, says, off
        this block (``new_invariant``); answer the block."""
        if self._member_held(member) is not None:
            return OoadClass.remove_invariant(self, member, invariant)
        return self._summary_written(self._summary.without_rule((self._responsibility_at(member), Name(invariant).kebab)))

    @mcp
    @agent_tool
    def new_responsibility(self, name: str, text: str = "") -> "DomainClass":
        """Write a responsibility in this block's summary: a bullet that names name in bold, the concept with a link to
        the block it involves, such as `Answers whether a [Plan](#plan) qualifies.`, and text after it, which says how;
        after the responsibilities it has; answer the block. Its rules are written under it by ``new_invariant``. A
        name the summary names already is refused (*ClassRuleNotWritten*)."""
        return self._summary_written(self._summary.with_responsibility(name, text))

    @mcp
    @agent_tool
    def remove_responsibility(self, responsibility: str) -> "DomainClass":
        """Take the responsibility at responsibility, a path as the knowledge graph holds it, off this block's summary,
        with the rules written under it; answer the block."""
        local = self._responsibility_at(responsibility)
        if not local:
            raise ClassRuleNotFound(f"{responsibility!r}, which is the block itself", [f"{self._graph_node.path}/{each.local_name}" for each in self._summary.bullets])
        return self._summary_written(self._summary.without_responsibility(local))

    def _responsibility_at(self, path: str) -> str:
        """The name, as a path names it, of the responsibility of this block's summary at path; empty for the block's own
        path, which names a rule of the whole block. Refused when path names neither (*ClassRuleNotFound*)."""
        own = self._graph_node.path
        if path.strip("/") == own:
            return ""
        held = [f"{own}/{each.local_name}" for each in self._summary.bullets]
        if path.strip("/") not in held:
            raise ClassRuleNotFound(f"{path!r}, which names no responsibility, property or operation of {own}", [own, *held])
        return path.strip("/").rsplit("/", 1)[-1]

    @property
    def _summary(self) -> ClassSummary:
        """The summary its card writes, with each rule of the whole class an older card lists under **Invariants** at its
        end; refused for a block with no card, which writes no summary (*OwnLinesNotWritten*)."""
        self._refused("edit_description")
        card = self._document_adapter().card_read(CardNodeLines(self._graph_node, self.persisted_on.file_texts, self._graph_node.places.get("markdown")).text)
        if card is None:
            raise OwnLinesNotWritten(self, "edit_description")
        return ClassSummary(ClassSummary(card.intent).with_class_rules(card.invariants))

    def _summary_written(self, summary: str) -> "DomainClass":
        """The block once its card's summary is written as summary, through the description edit, which the change log
        keeps (``edit_description``)."""
        return self.edit_description(summary)

    def _identity_kept(self, path: str, kind: str | None) -> None:
        """Have the block at path, now of kind, hold exactly one identity as an entity or a root, and none as a value
        object: one called after it, such as `orderLineId: OrderLineId`, set when it holds none (``set_identity``); of
        several, the one that names it most surely kept (``_identity_properties``); and each property that names its
        identity and is not kept taken off (``remove_member``), each edit written in every format."""
        identities = self._block_held_at(path)._identity_properties
        if kind in ("Entity", "EntityRoot") and not identities:
            self._block_held_at(path).set_identity(f"{variable_of(self.name)}Id: {self.name}Id")
            return
        kept = self._identities_kept(identities, kind)
        for member in (each for each in identities if each not in kept):
            self._block_held_at(path).remove_member(member)

    def _identities_kept(self, identities: list[str], kind: str | None) -> list[str]:
        """Which of identities, the paths of the properties that name this block's identity, the surest first, a block
        of kind keeps: an entity or a root the first; a value object none; any other kind all."""
        if kind == "ValueObject":
            return []
        return identities[:1] if kind in ("Entity", "EntityRoot") else identities

    def _block_held_at(self, path: str) -> "DomainClass":
        """The block the graph holds at path now, named by the file its tools named this block by: once marked, a block
        read from its card is read again from it as the kind its stereotypes make it, a node of its own."""
        node = next(each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if each.type in BUILDING_BLOCK_KINDS)
        return DomainClass.from_graph_node(node, node.practice, self.change_file)

    @property
    def _identity_properties(self) -> list[str]:
        """The path of each property of this block that names its identity (``identities_of``), as its card declares
        them, or the class the code declares it as when it has no card of its own: the one called after the block first,
        then each typed after it, then its `id`, since `id: Id` may be any id while `key: OrderLineId` is the block's."""
        node = self._graph_node
        index = node.practice.reading.in_graph.edge_index
        owned = [edge.child for edge in index.leaving(node) if edge.kind == "owns" and edge.child.type == "Property"]
        if not owned and self._declared_class is not None:
            owned = [edge.child for edge in index.leaving(self._declared_class) if edge.child.type == "Property"]
        named = identities_of(self.name, [(each.name, each.get_fact("value_type") or "") for each in owned])
        called_after = Name(f"{self.name}Id").kebab
        surest_first = sorted((each for each in owned if each.name in named), key=lambda each: (Name(each.name).kebab != called_after, Name(each.name).kebab == "id"))
        return [each.path for each in surest_first]

    def _marked(self, stereotypes: list[str]) -> "DomainClass":
        """This block marked with stereotypes, as any class is (``OoadClass.set_stereotypes``)."""
        return OoadClass.set_stereotypes(self, stereotypes)

    @property
    def stereotypes_held(self) -> list[str]:
        """The stereotypes the graph's block carries, as the file it was read from writes them."""
        declared = self._declared_class
        return list((declared or self._graph_node).get_fact("stereotypes") or [])

    def _kind_let_change(self, kind: str | None) -> None:
        """Refuse a change of this block to kind that its aggregate does not allow (*AggregateParts*)."""
        node = self._graph_node
        parts = AggregateParts.holding(node)
        if parts is None or kind == node.type:
            return
        edit = f"making {node.path} a {kind or 'class of no building block'}"
        parts.let_become(edit, node, kind)

    def removed(self) -> "DomainClass":
        """Take this block out as any node is; the only root of an aggregate that still holds other parts, its
        repository among them, is refused before any line is written (*AggregateRuleBroken*)."""
        parts = AggregateParts.holding(self._graph_node)
        if parts is not None:
            parts.let_go(f"removing {self._graph_node.path}", self._graph_node)
        if not self._is_written_whole:
            return super().removed()

        def edit(sections: "DescribedSections", line: int) -> None:
            block = DescribedBlock(sections, line)
            self._reactions_taken_out = block.reactions
            block.removed()
            self._names_left_alone = block.cards_naming

        self.edited_with_code("remove", edit, ClassRemovedInCode(self._graph_node))
        return self

    @property
    @data_field
    def reactions_taken_out(self) -> list[str]:
        """After a domain service is removed, each event the event map had it react to, by its path, such as
        `ordering/order/order-placed`: what it did then, nothing does any more, so look at each. Empty after any other
        edit."""
        return self.__dict__.get("_reactions_taken_out", [])

    @property
    @data_field
    def names_left_alone(self) -> list[str]:
        """After a factory, a specification or a domain service is removed, each member of another block's card that still
        names it, such as `ordering/basket/basket: + pay(till: Checkout): void`. Empty after any other edit."""
        return self.__dict__.get("_names_left_alone", [])

    @property
    @data_field
    def code_left_alone(self) -> list[str]:
        """After what a factory, a specification or a domain service is linked to is edited, each line of code that calls
        an operation of it that takes something else now, such as `ordering/basket/basket.py line 21:
        till.checkOut(self)`: hand it what the operation takes; and each parameter of that operation its card does not
        show, such as `...codes: string[]`, which stays as it was. After any edit of a block its code declares and
        nothing marks as the block, where that class is and what to mark it with (*UnmarkedClass*), since the edit
        is then on the card alone; and after one whose operation's code cannot be read, where that operation is. Empty
        after any other edit."""
        return self.__dict__.get("_code_left_alone", [])

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What an edit left for a person to look at, told for each edit of a batch too."""
        left = {"reactions_taken_out": self.reactions_taken_out, "names_left_alone": self.names_left_alone, "code_left_alone": self.code_left_alone}
        return {**super().told_with_answer, **{name: said for name, said in left.items() if said}}

    def written_everywhere(self, change: "NodeChange") -> None:
        """Once every format wrote the removal of a block code declares, have the graph read again the code that
        declared it and the document of its card, so it holds what a read of both files gives: the class's neighbours
        no longer name it, and no member of its card is left behind (card 8cfd345b1482)."""
        super().written_everywhere(change)
        if change.operation != "remove" or not change.written_at.code:
            return
        files = {change.file, *change.written_at.cards.values(), *(file for declaring in change.written_at.code.values() for file in declaring)}
        self.persisted_on.reads.refresh([str(self._source_root / file) for file in sorted(files)], checks=False)

    @mcp
    @agent_tool
    def rename(self, name: str) -> "DomainClass":
        """Rename this building block on its card, in its code and wherever another node of its file names it, and
        answer it. A root's repository is called after it, so the repository called `{Root}Repository` is renamed too;
        when either rename fails, both are put back (*FilesOfEdit*)."""
        node = self._graph_node
        parts = AggregateParts.holding(node) if node.type == "EntityRoot" else None
        repository = parts.repository if parts is not None else None
        keeps_name = repository is not None and repository.name == TacticalClass(self).repository_name
        if self.persisted_on.changes.is_making:
            return self._renamed(name)
        with FilesOfEdit(self.persisted_on).or_taken_back(but_for=(FileChangedOutside,)):
            renamed = self._renamed(name)
            if keeps_name:
                DomainClass.from_graph_node(repository, node.practice, self.change_file)._renamed(f"{name}Repository")
        return renamed

    def _renamed(self, name: str) -> "DomainClass":
        """This block alone renamed, as any node is (``PersistentNode.rename``), its own card and each that names it
        then read again, since a member keeps the name of the class that declares it."""
        node, naming = self._graph_node, self._cards_naming
        self.refused_if_not_renamable(name)
        with self.renamed_among_shared_names(name):
            renamed = PersistentNode.rename(self, name)
        self._document_read_again({node.path, *(each.path for each in naming)})
        return renamed

    @property
    def _cards_naming(self) -> "list[Node]":
        """Each block of the graph a member of which the graph links to this one."""
        index = self._graph_node.practice.reading.in_graph.edge_index
        return [owner for edge in index.reaching(self._graph_node) if edge.kind in _REFERENCES and (owner := index.direct_parent(edge.parent)) is not None]

    def moved_before(self, other: PersistentNode) -> "DomainClass":
        """Move this block's card to just before other's, as any node's, then have the graph order the aggregate's blocks
        as the document now does: a root takes the repository written inside its card along."""
        super().moved_before(other)
        if Format(self.lines_format).name == "markdown":
            self._graph_node.practice.reading.sections_read_again(self.change_file)
        return self

    def moved_under(self, parent: PersistentNode, before: str = "") -> "DomainClass":
        """Move this block's card under parent, another aggregate of its document or its own, the base class's
        ``move_under`` tool, whether the document or the code that declares it names it; the class code declares it as
        goes with it to the code that declares parent's classes (*BlockClassMove*). A move that takes an aggregate's
        only root from its parts, puts a second root or repository in parent, or leaves its class no file to go to, is
        refused before any line is written (*AggregateRuleBroken*, *ClassNotMovable*); one that fails partway puts its
        card and each code file back (*FilesOfEdit*)."""
        node = self._graph_node
        place = node.practice.reading.document_place
        card_place = place(node)
        named_by_card = DomainClass.from_graph_node(node, node.practice, card_place.file) if card_place is not None else self
        move = named_by_card.move_checked(parent, before)
        if move.changes_nothing:
            return self
        class_move = self._class_move_let(move)
        left, joined = [], []

        def edited(sections: "DescribedSections", line: int) -> None:
            card = sections.card(line)
            holder, taker = sections.holder_of(card), sections.aggregate(place(move.parent).line)
            beside = sections.card(place(move.sibling).line) if move.sibling is not None and move.sibling.type in BUILDING_BLOCK_KINDS else None
            left.extend(holder.place_labels)
            joined.extend(taker.place_labels)
            holder.classes.remove(card)
            taker.put_card(card, beside)

        def taken() -> None:
            MovedInGraph(node.practice.reading.in_graph, node.source.file).made_under(node, move.parent, move.sibling)

        with self.files_together(class_move.files if class_move is not None else []).or_taken_back():
            self.document_edited("move_under", edited, taken)
            if class_move is not None:
                class_move.made(left, joined)
                self._added = self._block_read_again(f"{move.parent.path}/{node.local_name}", card_place.file)
        return self

    def _class_move_let(self, move: NodeMove) -> "BlockClassMove | None":
        """The move of the class code declares this block as to the code of the aggregate move takes the block to, once
        both aggregates let the block move (*AggregateParts*); none for a block no code declares, or one that stays in
        its aggregate."""
        node, declared = self._graph_node, self._declared_class
        parts, joined = AggregateParts.holding(node), AggregateParts(move.parent)
        if parts is None or parts.aggregate is move.parent:
            return None
        edit = f"moving {node.path} to {move.parent.path}"
        parts.let_go(edit, node)
        joined.let_in(edit, node.type)
        if declared is None:
            joined.let_in_code(edit, node.type)
            return None
        return BlockClassMove(declared, joined.file_for_class(edit, declared.source.file)).checked()

    def _block_read_again(self, path: str, document: str) -> "Node":
        """The block at path, once the graph read document, which writes its card, again beside its class in the code
        the class went to, so the two are joined as a read of both files joins them."""
        self.persisted_on.reads.refresh([str(self._source_root / document)], checks=False)
        return next(each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if each.type in BUILDING_BLOCK_KINDS)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a building block: its identity and its links are rendered in each format, in code
        on the lines of the members they change, whichever file its tools named it by; a name or a removal written on the
        card and in the code together (``_is_written_whole``) is written already; and every other edit is written
        as a DDD node's (``DomainNode.writes_edit_in``)."""
        if edit in ("rename", "remove") and format not in DRAWN_FORMATS and self._is_written_whole:
            return EditWrite.OWN_LINES if format == self.lines_format == "markdown" else EditWrite.NOTHING
        if edit != "set_identity" and edit not in LINK_EDITS:
            return super().writes_edit_in(format, edit)
        return EditWrite.RENDERED if Format(format).is_code else self._renders_in(format, edit)

    def member_of(self, declaration: str) -> "Property | Operation":
        """The member declaration writes as a member line of its card, for the base class's ``new_member`` tool: the
        card notation of a Clean Engineering class, which a DDD card writes its members in (``member_declared``)."""
        return member_declared(declaration)

    @mcp
    @agent_tool
    @persisted
    def new_class_after(self, name: str, stereotypes: list[str], description: str = "") -> "Node":
        """Add a building block called name, the kind its stereotypes name, such as `Value Object` or `Entity`, with
        description as what it is, just after this block's card under the same aggregate in the document that describes
        it, whether the document or the code that declares it names this block; answer it. Stereotypes that name no building block are refused before any line is written
        (*NoBuildingBlockNamed*), since every DDD class carries one."""
        card = DomainClass.from_stereotypes(name, stereotypes, building_block=True)
        parts = AggregateParts.holding(self._graph_node)
        if parts is not None:
            parts.let_in(f"adding {name}", kind_named_by(stereotypes))
            parts.let_in_code(f"adding {name}", kind_named_by(stereotypes))
        card.intent = description.strip()

        def edit(sections: "DescribedSections", line: int) -> None:
            beside = sections.card(line)
            described = sections.holder_of(beside)
            following = described.classes[next(at for at, each in enumerate(described.classes) if each is beside) + 1:]
            described.put_card(card, next(iter(following), None))

        self.document_edited("new_class_after", edit)
        index = self._graph_node.practice.reading.in_graph.edge_index
        self._added = next(each for each in index.direct_children(index.direct_parent(self._graph_node)) if each.local_name == Name(name).kebab)
        return self._added

    def renamed_on_own_lines(self, lines: "NodeLines", name: str) -> None:
        """Write name as the building block's name on lines, its own lines in one of its files: the block rendered
        again with the new name by the adapter of the format that writes that file, its card in a DDD document or its
        declaration in code (``_span_rendered``), every line the rename does not change as it was. The class code
        declares it as, found by its `isA` link, is called name too, as a read of the renamed code calls it. In code the
        name is written on the declaration line alone, as that class writes its own rename (``CodeClass``
        ``renamed_on_own_lines``): a render of the whole block lines up with the file nowhere near its declaration, so a
        factory code declares was not renamed (card f5dd02735902). The other cards and the code that name it are written
        as its references are (``references_renamed``)."""
        if self._is_written_whole:
            self._renamed_with_code(name)
            return
        format, declared = self._format_of(lines), self._declared_class
        if Format(format).is_code and declared is not None:
            OoadClass.from_graph_node(declared, declared.practice, lines.place.file if lines.place is not None else "").renamed_on_own_lines(lines, name)
        elif not self._span_rendered(format, lines.place, "rename", {"name": name}):
            raise OwnLinesNotWritten(self, "rename")
        if declared is not None:
            NodeNames(declared.practice.reading.in_graph).call(declared, name)

    def _renamed_with_code(self, name: str) -> None:
        """Call this block name in the whole of its document and in its code, every file put back when one cannot be
        written (``edited_with_code``). The graph reads the files again once the edit is made (``written_everywhere``),
        since the edit goes on with this node."""
        node, naming = self._graph_node, {owner.path for owner in self._cards_naming}
        in_code = ClassRenamedInCode(node, name)
        with self.files_together(in_code.files).or_taken_back():
            self.document_edited("rename", lambda sections, line: DescribedBlock(sections, line).renamed(name, naming), lambda: NodeNames(node.practice.reading.in_graph).call(node, name))
            in_code.written()
        self._renamed_files = in_code.files
        self._cards_left_naming = in_code.left_alone

    def references_renamed(self, format: str, old: str, new: str) -> None:
        """Write new in place of old wherever format's code names the block, as any class does; in the code that
        declares it, each class beside it names it new among its peers too (``_peers_renamed``). One written whole
        (``_is_written_whole``) has them written already."""
        if self._is_written_whole:
            return
        super().references_renamed(format, old, new)
        declared = self._declared_class
        if Format(format).is_code and declared is not None:
            self._peers_renamed(declared.source.file, old, new)

    def _peers_renamed(self, file: str, old: str, name: str) -> None:
        """Have each block of its aggregate that file, its code, declares, and the class it is declared as, name it name
        among the classes beside it in that file (``peer_names``), where they named it old, as a read of the renamed
        code names them: another class of the file called old keeps its name, its place among the peers told by the
        line each is declared on."""
        index = self._graph_node.practice.reading.in_graph.edge_index
        aggregate = index.direct_parent(self._graph_node)
        blocks = [each for each in index.direct_children(aggregate) if each.source is not None and each.source.file == file] if aggregate is not None else []
        declared = [edge.child for block in blocks for edge in index.leaving(block) if edge.kind == "isA"]
        renamed = self._declared_class
        sharing = [each for each in renamed.practice.reading.in_graph.nodes("OoadClass") if each.name == old and each.source is not None and each.source.file == file]
        above = sum(1 for each in sharing if each.source.start_line < renamed.source.start_line)
        for node in (*blocks, *declared):
            peers = list(node.get_fact("peer_names") or [])
            at = [index for index, peer in enumerate(peers) if peer == old]
            if above < len(at):
                peers[at[above]] = name
                node.set_fact("peer_names", peers)

    def _format_of(self, lines: "NodeLines") -> str:
        """The format that writes lines' file: the format of the block's place there, or its own file's."""
        node = self._graph_node
        file = lines.place.file if lines.place is not None else node.source.file
        return next((format for format, at in node.places.items() if at.file == file), self.lines_format)

    def span_edited(self, read: PersistentNode, operation: str, arguments: dict) -> None:
        """Make operation's edit on read, this block as a format's adapter read it from its card or its declaration: what
        it is written under its card's heading; code takes no member a card declares, so its declaration is left as it was;
        every other edit, its rename, a new member and its doc comment in code among them, as any class makes it. An edit the block cannot take is refused
        before any line is written (``_refused``)."""
        self._refused(operation)
        if operation in LINK_EDITS and self._is_block_link(arguments["relation"]):
            self.link_fields[arguments["relation"]].made_on(read, self._link_change(operation, arguments))
        elif operation == "set_identity":
            identity_set(read, read.member_of(arguments["declaration"]))
        elif operation in ("set_stereotypes", "set_bases") and isinstance(read, DomainClass) and read.written_in_root:
            # Its line in the root's card says it is a repository and no more, so it would take the edit and lose it.
            raise OwnLinesNotWritten(self, operation)
        elif operation == "edit_description" and isinstance(read, DomainClass):
            read.intent = arguments["description"].strip()
            if read.lists_invariants:
                # The rules its **Invariants** listed go to the summary's end, unless the description states them.
                read.intent, read.lists_invariants = ClassSummary(read.intent).with_class_rules(read.invariants), False
            read.invariants = ClassSummary(read.intent).class_rules
        elif operation == "new_member" and not isinstance(read, DomainClass):
            return
        else:
            super().span_edited(read, operation, arguments)

    def span_holds_edit(self, read: PersistentNode, operation: str, arguments: dict) -> bool:
        """Whether read, this block as a format read it, is already as the edit leaves it: for a link of a building
        block, its members name what the edit links it to and not what it takes out, since a block's link is the type
        of one of its members; any other edit as a class holds it."""
        if operation in LINK_EDITS and self._is_block_link(arguments["relation"]):
            return self.link_fields[arguments["relation"]].is_made_on(read, self._link_change(operation, arguments))
        return super().span_holds_edit(read, operation, arguments)

    def reference_renamed(self, old: str, name: str) -> None:
        """Name name where a member of this card names the class old: a property's type, an operation's parameters, what
        it answers and what it calls, as the card writes them once that class is renamed."""
        word = re.compile(rf"\b{re.escape(old)}\b")
        for member in (*self.properties, *(parameter for operation in self.operations for parameter in operation.parameters)):
            member.type_hint = word.sub(name, member.type_hint or "")
        for operation in self.operations:
            operation.return_type = word.sub(name, operation.return_type or "")
            operation.callees = [word.sub(name, callee) for callee in operation.callees]

    @property
    def constructors(self) -> list[Any]:
        """Each constructor the card writes, whichever way it names one."""
        return [each for each in self.operations if self.is_constructor(each)]

    def called(self, name: str) -> None:
        """Call the block this card describes name, its constructor, which a card names after its class, with it."""
        for each in (self, *(each for each in self.constructors if each.name == self.name)):
            each.name = name

    def given_payload(self, carried: list[Property]) -> None:
        """Have this card, an event's, hold exactly the properties carried, and each constructor it writes take each one
        added, no more each one taken off, and each other as its type is now. A property it holds already stays the one a
        person wrote, in its place and with every word on it, whose type alone changes; one added goes after the one
        before it in carried."""
        held = self.plain_properties
        holds = [each for each in held if any(is_one_name(each.name, prop.name) for prop in carried)]
        for at, prop in enumerate(carried):
            kept = next((each for each in holds if is_one_name(each.name, prop.name)), None)
            if kept is not None:
                kept.name, kept.type_hint = prop.name, retyped(kept.type_hint, prop.type_hint)
                continue
            above = next((place for place, each in enumerate(holds, 1) if at and is_one_name(each.name, carried[at - 1].name)), 0)
            holds.insert(above, prop)
        self.properties = holds
        for constructor in self.constructors:
            off = [each for each in held if not any(is_one_name(each.name, kept.name) for kept in carried)]
            constructor.parameters = [each for each in constructor.parameters if not any(is_one_name(each.name.rstrip("?"), gone.name) for gone in off)]
            for prop in carried:
                taken = next((each for each in constructor.parameters if is_one_name(each.name.rstrip("?"), prop.name)), None)
                if taken is not None:
                    taken.type_hint = prop.type_hint
                elif not any(is_one_name(each.name, prop.name) for each in held):
                    constructor.parameters = [*constructor.parameters, *self.member_of(f"+ {self.name}({prop.name}: {prop.type_hint})").parameters]

    def _span_rendered(self, format: str, place: "Location | None", operation: str, arguments: dict, logged: bool = False) -> bool:
        """Write operation's edit in format, as any class's is; a link's or the identity's is written in code on the
        lines of the members it changes, every other line as a person wrote it (*MembersInCode*), with the import of each
        type they then name that the file does not have (*TypeImports*)."""
        is_own = operation == "set_identity" or (operation in LINK_EDITS and self._is_block_link(arguments["relation"]))
        if operation == "new_member" and Format(format).is_code and self._declared_class is not None:
            return self._member_rendered_in_code(lambda: super(DomainClass, self)._span_rendered(format, place, operation, arguments, logged))
        if not is_own or not Format(format).is_code:
            return super()._span_rendered(format, place, operation, arguments, logged)
        if operation in LINK_EDITS and self._is_written_whole:
            # Written with the card already (*ClassLinkedInCode*), but for what it left for a person and told.
            return True
        return self._own_edit_rendered(format, place, operation, arguments, logged)

    def _own_edit_rendered(self, format: str, place: "Location | None", operation: str, arguments: dict, logged: bool) -> bool:
        """Write operation, an edit only a building block has, in the code format writes, on the lines that declare it."""
        written = self._written_by(format)
        lines = written.span_lines_edited(self.persisted_on.file_texts, place, operation)
        read = written.span_read(lines.text, self._formats_writing(format).adapter_class(format)) if lines is not None else None
        if read is None:
            return False
        declared = self._declared_class or self._graph_node
        # By the class the code declares, whose practice reads where each other class is declared.
        imports = TypeImports(OoadClass.from_graph_node(declared, declared.practice), format, place)
        return MembersInCode(read, lines.text).written_over(lines, lambda held: self.span_edited(held, operation, arguments), imports, logged)

    def _member_rendered_in_code(self, rendered: "Callable[[], bool]") -> bool:
        """Have rendered write a new member in the code, the block and the class the code declares it as ending on the
        member's last line when it is written after the class's last one: under decorators, which begin the lines
        written above the class's own first line, the writer does not count those lines as the class's."""
        held = [self._graph_node.source, self._declared_class.source]
        ends = [each.end_line for each in held]
        path = self._source_root / held[1].file
        lines = len(self.persisted_on.file_texts.of(path))
        is_written = rendered()
        added = len(self.persisted_on.file_texts.of(path)) - lines
        for source, end in zip(held, ends):
            if source.file == held[1].file and source.end_line == end:
                source.end_line = end + added
        return is_written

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
        if operation in self._whole_edits:
            self._whole_edit_taken(self.change_file)
            return
        self._member_edit_taken(moved, operation, arguments)
        # An edit named by the block's code has the document read again once the document takes it (rendered_at).
        if self.span_is_card:
            self._document_read_again({self._graph_node.path} if self._read_from_code else set())

    def _document_read_again(self, cards: set[str] = frozenset()) -> None:
        """Have the graph link this block again as the document of its card now joins it to others, when one draws it: an
        edit that takes its members off or makes it another kind takes off the links they wrote. The blocks at cards
        hold the members their cards now declare."""
        place = self._graph_node.practice.reading.document_place(self._graph_node) if self._graph_node.source else None
        if place is not None:
            self._graph_node.practice.reading.sections_read_again(place.file, cards)

    def _member_edit_taken(self, moved: "MovedInGraph", operation: str, arguments: dict) -> None:
        """Have the graph take an edit of the block's stereotypes, its bases, its description or one of its members."""
        node = self._graph_node
        declared = self._declared_class
        if self._card_of_code and operation in (*self._members_edits, "new_member", "edit_description"):
            # The document is read again for these (span_taken); the class the code declares takes a member from its
            # code, and keeps the description its doc comment gives it, which the block answers as its own.
            return
        if self._named_by_its_card:
            self.read_again_from_span(moved)
            if operation == "move_member_to":
                self.member_edits.target_taken(arguments, self.lines_format)
        elif not (operation in self._members_edits and not self._has_card):
            super().span_taken(moved, operation, arguments)
        if declared is None or operation not in self._declared_edits:
            return
        declared_class = OoadClass.from_graph_node(declared, declared.practice)
        declared_class.span_taken(MovedInGraph(declared.practice.reading.in_graph, declared.source.file), operation, arguments)
        if self._read_from_code:
            node.practice.reading.block_retyped(node, kind_named_by(declared.get_fact("stereotypes") or []))

    def rendered_at(self, place: "Location", operation: str, arguments: dict) -> None:
        """Have the graph take an edit rendered at place once the graph took it from the file the tools named the block
        by: a link's or the identity's members, as that file now writes them; any other, as any class takes it."""
        reading = self._graph_node.practice.reading
        if operation in self._whole_edits:
            self._whole_edit_taken(place.file)
        elif operation in (*self._members_edits, "new_member") and place.file == self._graph_node.source.file and self._read_from_code:
            self._declared_members_taken(arguments)
        elif reading.describes_the_domain(reading.root / place.file):
            self._document_read_again({self._graph_node.path})
        else:
            super().rendered_at(place, operation, arguments)

    def _whole_edit_taken(self, file: str) -> None:
        """Have the graph hold the block's members as file, the document of its card or the code that declares it, now
        writes them: the document's sections read again, or the members of the class the code declares."""
        reading, declared = self._graph_node.practice.reading, self._declared_class
        if declared is not None and declared.source.file == file:
            self._declared_members_taken({})
        else:
            reading.sections_read_again(file, {self._graph_node.path})

    def _declared_members_taken(self, arguments: dict) -> None:
        """Have the graph hold the members of the class the code declares the block as, as the code now writes them, and
        the block the names of its properties there, which a block read from code keeps as a fact of its own."""
        node, declared = self._graph_node, self._declared_class
        taken = MovedInGraph(declared.practice.reading.in_graph, declared.source.file)
        declared_class = OoadClass.from_graph_node(declared, declared.practice)
        declared_class._members_read_again(taken, {"named_before": {"member": ""}, **arguments})
        if node.has_fact("property_names"):
            # The properties the class declares, not each field its constructor assigns, as a read of the code keeps them.
            node.set_fact("property_names", sorted(member.name for member in declared_class._code_members() if member.type == "Property"))

    # The edits to a member a card holds; a block with no card holds its members on the class code declares it as.
    _members_edits = ("remove_member", "rename_member", "edit_member", "move_member_before", "move_member_to")
    # The edits the class code declares a block as takes too, as Clean Engineering's class takes them: what a card says
    # of the block alone, its description and a member only a card declares, stays off the class.
    _declared_edits = ("set_stereotypes", "set_bases", *_members_edits)

    @property
    def span_is_card(self) -> bool:
        """Whether its own span in the file its tools named it by is its card: a DDD format that writes each card on
        lines of its own, as the domain model document does (``BoundedContextMap.writes_cards_on_own_lines``). A block
        no practice read is its card, as a format's adapter reads one from its lines for an edit (``span_read``)."""
        practice = self._graph_node.practice
        if practice is None:
            return True
        adapter = practice.formats.adapter_class(self.lines_format)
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

    @property
    def _card_of_code(self) -> bool:
        """Whether its tools named the block by its card while the graph reads it from the code that declares it."""
        return self._read_from_code and self._has_card and self.span_is_card

    def _refused(self, operation: str) -> None:
        """Refuse operation when the block cannot take it (*OwnLinesNotWritten*): a new member on a block code declares,
        which the graph reads from its code and cannot read again from its card; a description on a block with no
        card, since code writes none."""
        if (operation == "new_member" and self._read_from_code and not self._card_of_code) or (operation == "edit_description" and not self._has_card):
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
        """An empty card for `Name <<Stereotype>> … : Base`, holding the bases its heading names."""
        card = DomainClass.from_stereotypes(plain_class_name(heading), marks_in(heading))
        card.bases = base_names(heading)
        return card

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
        """The card's name, its stereotypes and the bases it extends: `MultiLineDiscount <<Value Object>> : Discount`."""
        marked = f"{self.name} {' '.join(f'<<{item}>>' for item in self.stereotypes)}".rstrip()
        return f"{marked} : {', '.join(self.bases)}" if self.bases else marked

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

    @classmethod
    def replayed_at(cls, change: NodeChange, call: ToolCall) -> PersistentNode:
        """The block at the change's path in its file, as a class is found (``OoadClass.replayed_at``); for a change
        named by the code its class has since left with it for another aggregate's (*BlockClassMove*), the block at that
        path, the one the move gave it (``Graph.node_changed_by``), in the code that declares it now, so the formats
        written after the move's answer, and a replay, find it."""
        try:
            return super().replayed_at(change, call)
        except PersistentNodeNotFound:
            if not _is_code(change.file):
                raise
            in_graph = call.session.session_graph.graph.practices.of(cls.practice_class).reading.in_graph
            moved = next((each for each in in_graph.nodes_at_path(change.node_path) if each.type in BUILDING_BLOCK_KINDS and each.source is not None and _is_code(each.source.file)), None)
            if moved is None:
                raise
            return cls._standing_on_held(moved, moved.source.file)

def identities_of(block: str, properties: "list[tuple[str, str]]") -> list[str]:
    """The properties, each a name and its type, that name the identity of the block called block: called `id`, or
    called or typed after the block (`orderId: OrderId`)."""
    named = {"id", Name(f"{block}Id").kebab}
    return [name for name, hint in properties if Name(name).kebab in named or Name((hint or "").strip()).kebab == Name(f"{block}Id").kebab]


def identity_set(read: "OoadClass", identity: Property) -> None:
    """Have read, a block as a format's adapter read it, hold identity first among its properties, as the one it holds
    by that name, or the identity it had, declared again as identity; and no other property that names its identity."""
    earlier = identities_of(read.name, [(each.name, each.type_hint) for each in read.properties if isinstance(each, Property)])
    held = next((each for name in (identity.name, *earlier) for each in read.properties if each.name == name), None)
    if held is not None:
        held.name, held.type_hint = identity.name, identity.type_hint or held.type_hint
    others = [each for each in read.properties if each is not held and each.name not in earlier]
    read.properties = [held if held is not None else identity, *others]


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


@language_adapter(language="typescript")
@agent_toolset
class DomainEvent(DomainNode, Property):
    """One producer aggregate, one or many consumers, and a subject property."""

    _semantic_type_name = "DomainEvent"
    schema_types = ("domainEvent",)
    movable_under = ("Aggregate",)
    document_edits = frozenset({"rename", "remove", "move_under", "link", "unlink", "relink", "set_payload"})
    # The aggregate it is under is the one that publishes it.
    fact_tools = {"producer": "move_under"}
    facts_not_edited = {
        **dict.fromkeys(("type", "value", "hasType", "invokes"), "an event is named by its fact and holds its payload's properties; it has no type or value of its own and calls nothing"),
        # The aggregate it is under, which move_under changes, publishes it; set_payload writes its card's properties.
        "producer": "derived: read from the aggregate it is under",
        "payload": "derived: read from the properties its card declares",
    }
    tool_details = {
        "move_under": "The aggregate it is moved under publishes it from then on, and reacts to it no more.",
        "link": "The aggregate reacts to the event: it is named in the event map and lists the event under `consumes events:`.",
    }

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> "DomainEvent":
        """Call this event name, a fact in the past tense such as `OrderPlaced`, wherever its document names it: the
        aggregate that publishes it, each that reacts to it, the event map, its card, and the types and calls that name
        it; the class code declares it as, and each import of that class, is called name too; answer it. A name that says
        nothing that happened, or that another aggregate of the document publishes an event by, is refused
        (*AggregateRuleBroken*). Each line that still writes the old name, such as another document's, is named in the
        answer (``mentions_left``): look at each."""
        node = self._graph_node
        EventName(name, self._publisher, f"renaming {node.path}").checked()

        def taken() -> None:
            NodeNames(node.practice.reading.in_graph).call(node, name)
            self.name = name

        return self.event_edited("rename", lambda event: event.renamed(name), taken, ClassRenamedInCode(node, name))

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> "DomainEvent":
        """Take this event, with its payload, out of its document and off the knowledge graph: the aggregate that
        publishes it, each that reacts to it and the event map name it no more, and the code that declared it declares it no
        more; answer it, with each aggregate that reacted to it (``reactions_taken_out``), each line that still names it
        (``mentions_left``) and each line whose words of a person's went with it (``words_taken_out``). Refused while other code still
        reads its class (*AggregateRuleBroken*)."""

        def edit(event: PublishedEvent) -> None:
            self._reactions_taken_out = event.reacting
            event.removed()

        return self.event_edited("remove", edit, in_code=ClassRemovedInCode(self._graph_node))

    @mcp
    @agent_tool
    @persisted
    def set_payload(self, payload: list[str]) -> "DomainEvent":
        """Have this event carry exactly the properties payload declares, such as `orderId: OrderId`, on its card under
        the aggregate that publishes it, which is drawn when it has none, and on the class the aggregate's code declares it
        as, which is declared there when it has none. A field the class has of its own, a private one, a constant or one
        its card never named, stays, and a property the event carried already keeps its place and every word beside it;
        answer the event, with each line of code left for a person to look at (``code_left_alone``) and each line whose
        words went with a property taken off (``words_taken_out``)."""
        declared = [member_declared(each) for each in payload]
        if any(not isinstance(each, Property) for each in declared):
            raise AggregateRuleBroken("set_payload", f"{payload} declares an operation, and an event carries properties only, such as `orderId: OrderId`")
        refused_when_twice("set_payload", declared)

        carried = DomainClass.from_stereotypes(self.name, ["Domain Event"])
        carried.properties = declared

        in_code = EventPayloadInCode(self._graph_node, carried)

        def edit(event: PublishedEvent) -> None:
            if event.card is None:
                event.producer.put_card(carried)
            else:
                in_code.carried_until_now(event.card.properties)
            event.card.given_payload(declared)

        return self.event_edited("set_payload", edit, in_code=in_code)

    def moved_under(self, parent: PersistentNode, before: str = "") -> "DomainEvent":
        """Have parent, another aggregate of its document, publish this event, the base class's ``move_under`` tool, and
        the code that declares the classes of parent declare the event's."""
        node = self._graph_node
        place = node.practice.reading.document_place(node)
        named_by_card = DomainEvent.from_graph_node(node, node.practice, place.file) if place is not None else self
        move = NodeMove(named_by_card, parent, before).checked()
        if move.changes_nothing:
            return self

        def taken() -> None:
            MovedInGraph(node.practice.reading.in_graph, node.source.file).made_under(node, move.parent, move.sibling)

        return self.event_edited("move_under", lambda event: event.published_by(event.aggregate_of(move.parent)), taken, EventMovedInCode(node, move.parent))

    def _link_edited(self, edit: str, **arguments: str) -> "DomainEvent":
        """Make edit, one of the link tools', on the aggregates that react to this event, once it is checked
        (*LinkEdit*)."""
        try:
            LinkEdit.from_arguments(self, edit, arguments).checked()
        except LinkNotHeld as refused:
            self._refuse_reaction_in_words(LinkText(refused.link).path)
            raise
        links = self.link_fields[arguments["relation"]]
        for path in (LinkText(arguments[name]).path for name in LINK_EDITS[edit] if name):
            # A graph opened by names holds an aggregate no tool named yet without its code, which may still read the event.
            self._opened_beside(path)
        out, into = (links.target_of(self, LinkText(arguments[name]).path) if name else None for name in LINK_EDITS[edit])
        in_code = EventUnlinkedInCode(self._graph_node, out) if out is not None else None
        return self.event_edited(edit, lambda event: event.told_to(*(event.aggregate_of(each) if each is not None else None for each in (out, into))), in_code=in_code)

    def _refuse_reaction_in_words(self, path: str) -> None:
        """Refuse to take out the aggregate at path, which no link names as one that reacts to this event, when the
        document says in words that it does (*EventMapInWords*), so the refusal says what to write there."""
        reading = self._graph_node.practice.reading
        place = reading.document_place(self._graph_node)
        if place is not None:
            reading.sections_of(place.file).refuse_reaction_in_words(self.name, path)

    @property
    def _publisher(self) -> "Node":
        """The aggregate of the graph that publishes it."""
        return self._graph_node.practice.reading.in_graph.edge_index.direct_parent(self._graph_node)

    def _left_in_code(self, change: "NodeChange") -> list[str]:
        """The class that change leaves as it is, when it changes the event's own code: an event's links change none."""
        unmarked = UnmarkedClass.of(self._graph_node) if change.operation not in LINK_EDITS else None
        if unmarked is None:
            return []
        return unmarked.told or (UnmarkedClass.left_without(self._publisher, self.name) if change.arguments.get("payload") else [])

    def event_edited(self, operation: str, edit: "Callable[[PublishedEvent], None]", taken: "Callable[[], None] | None" = None, in_code: ClassInCode | None = None) -> "DomainEvent":
        """Make operation by edit, a change of this event in every place its document writes it (*PublishedEvent*), and
        in_code, the same change of the class code declares it as; an edit that fails partway puts the document and
        each code file back (*FilesOfEdit*)."""
        in_code = in_code or ClassInCode(self._graph_node)
        producer, name = self._publisher, self.name
        mentions = EventMentions(self._graph_node, in_code.declared_class) if operation in ("rename", "remove") else None
        self.edited_with_code(operation, lambda sections, _line: edit(PublishedEvent(sections, producer, name)), in_code, taken)
        self._code_left_alone = in_code.left_alone
        self._mentions_left = mentions.told() if mentions is not None else []
        return self

    @property
    @data_field
    def mentions_left(self) -> list[str]:
        """After the event is renamed or removed, each document of the domain, and each other file when code declares the
        event, that still writes its old name, with its lines and the first of them, such as
        `billing/.context/domain-model.md lines 10, 15: - OrderPlaced`: a domain model of another context that reacts to
        it, a type or a call a removal leaves, a sentence. Look at each and write what it should say now. Empty after any
        other edit."""
        return self.__dict__.get("_mentions_left", [])

    @property
    @data_field
    def reactions_taken_out(self) -> list[str]:
        """After the event is removed, each aggregate that reacted to it, by its path, such as `ordering/basket`, and each
        domain service that did, by its name: what it did then, nothing sets off any more, so look at each. Empty after
        any other edit."""
        return self.__dict__.get("_reactions_taken_out", [])

    @property
    @data_field
    def code_left_alone(self) -> list[str]:
        """After its payload is set, each line of code left as a person wrote it that a person is to look at: the
        constructor that does not set a property added, a line that still names one taken off, a field its card never
        named, and each line that makes the event and now gives it too little or too much, such as
        `shipping/van.py line 7: return OrderPlaced(1)`. After any edit of an event whose class nothing marks as one,
        where that class is and what to mark it with (*UnmarkedClass*), since the edit is then in the document
        alone. Empty after any other edit."""
        return self.__dict__.get("_code_left_alone", [])

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """What an edit left for a person to look at, told for each edit of a batch too."""
        left = {"reactions_taken_out": self.reactions_taken_out, "code_left_alone": self.code_left_alone, "mentions_left": self.mentions_left}
        return {**super().told_with_answer, **{name: said for name, said in left.items() if said}}

    def __init__(self, name: str = "", sequential_order: int = 0, **kwargs) -> None:
        super().__init__(name, sequential_order, kwargs.get("type_hint", ""))
        self.description = kwargs.get("description", "")
        self.producer = None
        self.consumers = []
        # Whether its aggregate's own lines name it, rather than the event map alone.
        self.is_listed = True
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
        which `BoundedContextMap.wire_events` reads back; one nobody reacts to names no consumer."""
        producer = _heading_link(self.producer) if self.producer is not None else ""
        consumers = ", ".join(item.name if isinstance(item, DomainService) else _heading_link(item) for item in self.consumers)
        return f"{self.name}: emitted by {producer}{f'; consumed by {consumers}' if consumers else ''}"


# The blocks whose edits are written on the card and in the code together, as those of a domain event are.
_WRITTEN_WHOLE = ("Factory", "Specification", "DomainService")
# The edits of a building block that change what its card says and nothing its class declares.
_EDITS_OF_CARD_ALONE = ("edit_description", "edit_field", "move_before", "new_class_after", *CONCEPT_EDITS)
# The links from a member of one card to the class it names: its type, its return type, and the calls it makes on it.
_REFERENCES = ("hasType", "returnType", "invokes")


def _card_of(callee: str, drawn_in: dict[str, str]) -> str:
    """The card the class callee calls is drawn in: the card drawn_in names for it, else its own."""
    return drawn_in.get(called_class(callee), called_class(callee))


def _heading_link(aggregate: "Aggregate") -> str:
    """aggregate as a link to its heading in the map that writes it: `[Order](#order)`."""
    return f"[{aggregate.name}](#{aggregate.anchor})"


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
