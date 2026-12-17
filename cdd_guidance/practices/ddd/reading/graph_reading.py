"""How DDD takes part in the graph: its bounded contexts come from the folders that hold ``.context/bounded-context.md``,
its aggregates from the folders that hold domain classes, and its building blocks from the classes Clean Engineering
read from code, each seen through the DDD stereotype its declaration gives it, or, in a folder that holds a domain, its
name; and from the bounded-context map and each domain model document, the contexts, aggregates, classes, integrations
and events they describe. One thing is one node: an aggregate a document describes and a folder holds, and a building
block a document describes and code declares, are each the folder's or the code's node, which keeps the document's
place too; a building block read from code is joined to the Clean Engineering class it is."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterator
from contextlib import contextmanager
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.agent_tools.progress import report_progress
from harness.annotations.name import Name
from harness.graph.documents_read import DocumentsRead
from harness.graph.earlier_reads import EarlierReads
from harness.graph.file_lines import text_at
from harness.graph.graph import READ_AT_FIDELITY, Node, PracticeNodes
from harness.graph.load_scope import lies_under
from harness.graph.schema_conformance import EXEMPT_FACT
from harness.graph.saved_graph import WRITTEN_IN_FACT, NodeIdentity
from harness.graph.saved_graph import FactValue
from harness.graph.location import Location
from harness.graph.node_creation import NodeCreation
from harness.graph.practice_node_types import PracticeNodeTypes
from harness.graph.practice_reading import PracticeReading, context_documents
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.markdown.markdown import MarkdownText
from harness.markdown.format import Format
from harness.graph.model_node import schema_sync_paused
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_lines import NodeLines
from harness.graph.rendered_over import RenderedOver
from harness.graph.kept_scans import KeptScans

from cdd_guidance.practices.clean_engineering.reading.code_read import CODE_FIDELITY, MODEL_FIDELITY
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT
from cdd_guidance.practices.clean_engineering.reading.drawn_documents import DrawnDocuments
from cdd_guidance.practices.source_code import HoldsProjectTestCode
from cdd_guidance.practices.ddd.model.aggregate_links import EventConsumers, MappedAggregates
from cdd_guidance.practices.ddd.model.block_links import AssociatedEntities, BlockLinks, CreatedRoot, JudgedObject, KeptRoot, WorkedOnAggregates
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.clean_engineering.model import Operation, Property
from cdd_guidance.practices.ddd.model.building_blocks import DomainEvent
from cdd_guidance.practices.ddd.model.class_summary import ClassSummary, Responsibility
from cdd_guidance.practices.clean_engineering.model.property import Invariant
from cdd_guidance.practices.ddd.model.nodes import Aggregate, AggregateLink, BoundedContext, ContextMapping, Integration
from harness.graph.files_of_edit import FilesOfEdit
from harness.process.whole_path import whole_path
from cdd_guidance.practices.ddd.reading.context_file_links import ContextFileLinks
from cdd_guidance.practices.ddd.reading.section_lines import SectionLines
from cdd_guidance.practices.ddd.reading.section_names import SectionIds, SectionNames, name_of_context
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS, KIND_OF_STEREOTYPE, TacticalClass, calls_a_repository, kind_named_by, repository_calls_in, marks_another_system, named_as_no_building_block

if TYPE_CHECKING:
    from collections.abc import Callable

    from harness.graph.edge import Edge
    from harness.guidance.guidance import PracticeGuidance

    from cdd_guidance.practices.clean_engineering.model import OoadClass

# DDD's code fidelity, which a building block whose class has a body is read at.
TACTICS_FIDELITY = "tactics"
# A link a root's code writes to the file of another root it holds a reference to: after a `// foreign` comment, or as
# the target of an integration its doc comment keeps (`---<<Customer/Supplier>>--> [Book](../book/book.py)`).
_LINKED_ROOT = re.compile(r"(?:-->|//\s*foreign)\s*\[[^\]]*\]\(\s*([^)\s#]+)[^)]*\)")
# A markdown link to a heading or a folder: its words, the path it names, and the anchor of the heading there.
_LINK = re.compile(r"\[(?P<words>[^\]]*)\]\(\s*(?P<path>[^)\s#]*)(?:#(?P<anchor>[^)\s]+))?\s*\)")
_DERIVE_PREFIX = re.compile(r"^derive\w*", re.IGNORECASE)
_ONLY_DELEGATES = re.compile(r"return\s+\w+\.\w+\s*\(")
_LOAD_NAMES = frozenset({"load", "get", "find", "fetch"})
# A load with no identity is fine when it returns the one record its store holds; it is wrong when it finds the
# identity in ambient state (the session, the request, a cookie, the signed-in user, the browser).
_AMBIENT_STATE = re.compile(
    r"(?<![A-Za-z])(?:[Ss]ession|[Cc]urrent|[Rr]eq(?:uest)?|[Cc]ookies?|[Aa]uth|[Ll]ogged|[Cc]tx|[Cc]ontext"
    r"|localStorage|sessionStorage|window|process\.env)(?![a-z])"
)
_REPOSITORY_LIFECYCLE = re.compile(r"^(?:add|remove|delete|find|get|load|save|store|fetch|by_id|find_by)", re.IGNORECASE)
_UI_METHODS = frozenset({"open", "isshowing", "close", "show", "hide", "select"})
_SCREEN_NAME = re.compile(r"^(Select|Screen|Dialog|Modal|View|Page)\w*$")
# Every kind of building block a class can be, by its stereotype or its name.
BLOCK_KINDS = frozenset(kind for _stereotype, kind in KIND_OF_STEREOTYPE)
# A React screen module, whose classes present the domain rather than belong to it.
_SCREEN_MODULE = ".tsx"
# The file whose folder is a bounded context: the folder holding .context/bounded-context.md.
BOUNDED_CONTEXT_MARKER = Path(".context") / "bounded-context.md"
# The words a document's name holds when it is a domain model, written with a hyphen or an underscore.
DOMAIN_MODEL_NAMES = ("domain-model", "domain_model")
# The words a document's name holds when it is the bounded-context map.
CONTEXT_MAP_NAMES = ("bounded-context-map", "bounded_context_map")
# The fact a bounded context keeps of the bounded-context map that heads it again, when another document, such as a
# domain model, heads it first: the map's path, so the graph places the map at the context's fidelity.
CONTEXT_MAP_FACT = "mapped_in"
_CONTEXT_FOLDER = ".context"
# A name a card's type writes, as an identifier is spelled: each is the class of that name its own document declares.
_TYPE_NAME = re.compile(r"[A-Za-z_$][\w$]*")


# The nodes a document writes as sections that hold others.
# The kinds of member a building block's card declares.
_MEMBER_KINDS = ("Property", "Operation")
_SECTION_TYPES = ("BoundedContext", "Aggregate")
# The edges a building block's card gives it and its members: what each types, returns and calls, and the blocks it
# depends on and, for a root, associates with.
_CARD_RELATIONS = ("hasType", "returnType", "invokes", "dependsOn", "associates", "accesses", "creates", "judges", "worksOn")


class BuildingBlock(Node):
    """A class Clean Engineering read, seen as the DDD building block its stereotypes or its name make it. It holds
    that class rather than a copy of it: the class's own facts are the class's, and the tactical facts DDD's rules read
    are this block's, worked out from the class's operations."""

    graph_facts = (
        "peer_private_operations",
        "public_derive_operations",
        "delegating_operations",
        "identity_free_loads",
        "named_for_its_kind",
        "public_operation_names",
        "lifecycle_operations",
        "drives_a_screen",
        "repository_calls",
    )

    def __init__(self, practice: PracticeGuidance, tactical: TacticalClass, kind: str) -> None:
        oclass = tactical.oclass
        super().__init__(practice, NodeIdentity(type=kind, node_id="", name=oclass.name), oclass.source)
        self.tactical = tactical

    @property
    def ooad_class(self):
        """The class Clean Engineering read, which this building block is."""
        return self.tactical.oclass

    @property
    def peer_private_operations(self) -> list[str]:
        return [op.name for op in self.ooad_class.operations if op.peer_private_access]

    @property
    def public_derive_operations(self) -> list[str]:
        return [op.name for op in self._public_operations if _DERIVE_PREFIX.match(op.name)]

    @property
    def delegating_operations(self) -> list[str]:
        return [op.name for op in self._public_operations if _ONLY_DELEGATES.search(op.body.text)]

    @property
    def identity_free_loads(self) -> list[str]:
        """Each load, get, find, or fetch with no parameter that finds its identity in ambient state."""
        return [
            op.name
            for op in self.ooad_class.operations
            if op.name.lower() in _LOAD_NAMES and not op.parameters and _AMBIENT_STATE.search(op.body.text)
        ]

    @property
    def named_for_its_kind(self) -> bool:
        """Whether the class's name follows the naming convention of the building block it is."""
        return self.tactical.name_says(self.type)

    @property
    def public_operation_names(self) -> list[str]:
        return [op.name for op in self._public_operations]

    @property
    def lifecycle_operations(self) -> list[str]:
        """The public operations that add to, find in, or remove from a collection."""
        return [name for name in self.public_operation_names if _REPOSITORY_LIFECYCLE.search(name)]

    @property
    def repository_calls(self) -> list[list[str]]:
        """Each operation of the class that calls a repository, with the call: an operation's body in code, its call
        arrows (``-> BookRepository.load(bookId)``) in a domain model."""
        return [[op.name, call] for op in self.ooad_class.operations
                for call in dict.fromkeys([*(callee for callee in op.callees if calls_a_repository(callee)), *repository_calls_in(op.body.text)])]

    @property
    def drives_a_screen(self) -> bool:
        """Whether the class behaves like a screen: it opens and shows, or its name is a screen's."""
        public = {name.lower() for name in self.public_operation_names}
        return bool(public & _UI_METHODS and ("open" in public or "isshowing" in public)) or bool(_SCREEN_NAME.search(self.name))

    @property
    def facts(self) -> dict:
        """The class's own facts but its places in files besides its own, which are the class's alone, such as its card
        in a Clean Engineering model document, then this building block's."""
        held = {key: value for key, value in self.ooad_class.facts.items() if key != WRITTEN_IN_FACT}
        return {**held, **super().facts}

    def has_fact(self, key: str) -> bool:
        return super().has_fact(key) or self.ooad_class.has_fact(key)

    def get_fact(self, key: str, default: FactValue = None) -> FactValue:
        """This building block's fact, else the class's own, else the nearest DDD node around it."""
        if not super().has_fact(key) and self.ooad_class.has_fact(key):
            return self.ooad_class.get_fact(key, default)
        return super().get_fact(key, default)

    @property
    def _public_operations(self) -> list:
        return [op for op in self.ooad_class.operations if op.name and not op.name.startswith("_")]


# The facts a building block keeps of its own, beside the facts of the class it is: its tactical facts, the fidelity it
# was read at, and the relationships it is exempt from.
# The facts a building block keeps of its own, never its class's: what it works out from its class's operations, and
# its places in the files besides its own, such as its card in the domain model, since a card of its class in a Clean
# Engineering model document is no place of the block.
_OWN_BLOCK_FACTS = (*BuildingBlock.graph_facts, READ_AT_FIDELITY, EXEMPT_FACT, WRITTEN_IN_FACT)


def _files_of_nodes(readings: list[PracticeReading | None]) -> list[set[Path]]:
    """For each of readings, every file its practice read a node from, as a whole path; none for a reading not given or
    not read from a folder yet. Each file's whole path is found once for all of them, however many nodes were read from
    it: a large graph holds thousands of nodes, many to a file, and finding a path asks the file system."""
    whole: dict[Path, Path] = {}

    def found_once(path: Path) -> Path:
        if path not in whole:
            whole[path] = whole_path(path)
        return whole[path]

    def files_of(reading: PracticeReading | None) -> set[Path]:
        root = reading.in_graph.source_root if reading is not None and reading.in_graph is not None else ""
        if not root:
            return set()
        named = {node.source.file for node in reading.in_graph.nodes() if node.source is not None and node.source.file}
        return {found_once(Path(root) / file) for file in named}

    return [files_of(reading) for reading in readings]


class DddNodeTypes(PracticeNodeTypes):
    """DDD's node types: a domain model lists its bounded contexts and a context its aggregates, and a responsibility
    a class's summary names holds the ``rules`` that govern it, so removing it removes them; a repository ``accesses``
    the root it keeps, and an entity root ``associates`` with each other root it holds a reference to."""

    child_lists = frozenset({"contexts", "aggregates", "rules"})
    edge_order = {"contexts": 2, "aggregates": 2, "accesses": 6, "associates": 7}
    display_labels = {
        "BoundedContext": "Bounded context", "EntityRoot": "Entity root", "ValueObject": "Value object",
        "DomainEvent": "Domain event", "DomainService": "Domain service", "ContextMapping": "Context mapping",
    }


class DddReading(HoldsProjectTestCode, PracticeReading):
    """How DDD takes part in the graph: it reads, after the Clean Engineering practice it extends, the bounded contexts
    its folders mark, the aggregates its folders hold, a building block for each class Clean Engineering read from
    code, and the aggregates its domain model documents describe; and it checks its own graph rules with Clean
    Engineering's."""

    reads_after = (CleanEngineering,)
    # What DDD reads of Clean Engineering's classes when a refresh reads it again only because Clean Engineering was:
    # whether a class carries a DDD stereotype or a model document describes it, the members each class owns, and the
    # classes its operations return. Its building blocks' copies of their classes' facts are renewed only where a
    # reading set one, which reads DDD again by itself (``PracticesReadAgain``).
    reads_of_earlier = {CleanEngineering: EarlierReads(facts=frozenset({"stereotypes", DESCRIBED_FACT}), edge_kinds=frozenset({"owns", "returns"}))}
    types = DddNodeTypes()
    # A building block's class is declared in the code, and the steps and examples of a story name it.
    linked_with = ("clean_engineering", "stories")
    # The writers the schema's written: blocks name: an aggregate's integrations, an event's consumers, and what each
    # building block is linked to by its members' types.
    link_writers = (MappedAggregates, EventConsumers, AssociatedEntities, KeptRoot, CreatedRoot, JudgedObject, WorkedOnAggregates)
    class_types = (*BUILDING_BLOCK_KINDS, "Aggregate", "DomainEvent")
    # The drawings rendered beside the documents the last read read, looked for as its files are placed.
    _drawn: DrawnDocuments | None = None
    # The files Clean Engineering and DDD read nodes from in the last read, worked out when first asked.
    _read: tuple[set[Path], set[Path]] | None = None
    # The files the graph placed at a DDD fidelity in the last read, worked out when first asked.
    _placed: set[Path] | None = None
    # Each file this reading asked the graph to read, to decide whether it is DDD's, with its modification time then,
    # so a file that holds no node is not asked for again until it changes.

    @property
    def root(self) -> Path:
        """The folder the practice reads its bounded contexts and aggregates from."""
        return Path(self.in_graph.source_root)

    def parts_as_read(self, file: str) -> "DomainModelAsRead":
        """file, a domain model document, as it reads now, once an edit put a new aggregate's lines in it
        (*DomainModelAsRead*)."""
        return DomainModelAsRead(self, file)

    def document_edited(self, node: Node, file: str, edit: "Callable[[DescribedSections], None]", taken: "Callable[[], None] | None" = None) -> bool:
        """Make edit, a change of the map DDD's markdown format reads from file, a document node is written in, on that
        map and write the lines it changed over the document's own, every other line as it was (*NodeLines*
        ``rendered_over``); then have the graph take what only the edit knows, such as a node's new parent (taken), and have the graph hold what the document now says (``sections_read_again``). Whether the
        document writes each changed line where the render places it, and so was written."""
        texts = self.graph.file_texts
        count = len(texts.of(self.root / file))
        lines = NodeLines(node, texts, Location(file, 1, max(1, count)))
        text = "\n".join(lines.text)
        edited = DescribedSections(file, text)
        before, cards = edited.lines, edited.cards
        edit(edited)
        after = edited.lines
        with self.sections_edited(file):
            if not lines.rendered_over(before, after):
                return False
            if taken is not None:
                taken()
            self.sections_read_again(file, {path for path, written in edited.cards.items() if cards.get(path) != written})
        return True

    def in_the_way(self, node: Node, file: str, edit: "Callable[[DescribedSections], None]") -> str:
        """Why file does not take edit (``document_edited``), and what to write there so that it does; empty when no line
        of it is in the way."""
        lines, before, edited = self._document_edit(node, file, edit)
        unheld = RenderedOver(before, lines.text).not_held(edited.lines)
        return f"it writes `{unheld.strip()}` in other words or at another place than a render of it does, so the edit does not find the line it changes; write that line so there, then make the edit again" if unheld else ""

    @contextmanager
    def sections_edited(self, file: str) -> Iterator[None]:
        """Run an edit of the sections file, a document that describes the domain, heads, with the own file of each
        bounded context linking them kept true (*ContextFileLinks*); when one of the files cannot be written, each is
        put back and the graph reads them again (*FilesOfEdit*)."""
        links = ContextFileLinks(self, file)
        with FilesOfEdit(self.graph, [self.root / file, *links.files]).or_taken_back(), links.kept():
            yield

    def explorer_creations(self, area: str = "") -> list[NodeCreation]:
        """A new Bounded Context at the root, at the top of the domain, made after the last top-level context a
        document describes (``BoundedContext.new_context_after``), since ``new_bounded_context`` nests the new one in
        its context (the person, 2026-12-16: "DDD a bounded context"). It goes after the last context of the document
        that describes the context the tree shows last, so it shows last and is written after every context of that
        document, never between two, even where the tree lists them in another order, as when each context's own file
        is read before the document. The tool names the context by the file the graph reads it from, its own file when
        it has one. None when no document describes a top-level context yet, which no tool starts."""
        places = {node: self.document_place(node) for node in self.in_graph.edge_index.direct_children(self.in_graph.root) if node.type == "BoundedContext"}
        described = {node: place for node, place in places.items() if place is not None}
        if area or not described:
            return []
        document = list(described.values())[-1].file
        last = max((node for node, place in described.items() if place.file == document), key=lambda node: described[node].line or 0)
        return [NodeCreation("Bounded Context", "bounded-context.new_context_after", {"file": last.source.file, "read_path": last.path})]

    def anchors_in(self, file: str) -> dict[int, str]:
        """The anchor each context and aggregate file heads is linked by, by its node's identity."""
        at_line = {section.start_line: section.anchor for section in MarkdownText(self._text_of(file)).sections()}
        places = {id(node): self.document_place(node) for kind in _SECTION_TYPES for node in self.in_graph.nodes(kind)}
        return {node: at_line[place.line] for node, place in places.items() if place is not None and _posix(place.file) == file and place.line in at_line}

    def links_renumbered(self, file: str, anchors: dict[int, str]) -> None:
        """Have each link file writes to one of its own headings open the heading it opened when anchors were its
        anchors (``anchors_in``), once a heading taken out changed the number of another of its words."""
        now = self.anchors_in(file)
        changed = {f"(#{was})": f"(#{now[node]})" for node, was in anchors.items() if now.get(node, was) != was}
        if not changed:
            return
        links = re.compile("|".join(re.escape(each) for each in changed))
        lines = NodeLines(self.in_graph.root, self.graph.file_texts, Location(file, 1, 1))
        lines.rewrite_file(links.sub(lambda found: changed[found.group()], self._text_of(file)))
        self.sections_read_again(file)

    def lines_of(self, file: str) -> list[str]:
        """The lines of file, by its path from the root, as an edit now leaves them."""
        return self._text_of(file).splitlines()

    def _text_of(self, file: str) -> str:
        return "".join(self.graph.file_texts.of(self.root / file))

    def document_place(self, node: Node) -> Location | None:
        """Where node, a context, an aggregate or a building block, is written in a document that describes the domain;
        none for one only code declares. A context read from the folder its own file marks keeps that file as its
        place, so its heading is found in the documents the last read held, domain models first."""
        found = next((place for place in node.places.values() if self.describes_the_domain(self.root / place.file)), None)
        return found if found is not None or node.type != "BoundedContext" else self._context_heading(node)

    def place_labels(self, aggregate: Node) -> list[str]:
        """Where the document that describes aggregate keeps it, as code names that place: the label of each context
        around it, outermost first, then its own name; nothing for one only code declares."""
        place = self.document_place(aggregate)
        if place is None:
            return []
        return self.sections_of(place.file).aggregate(place.line).place_labels

    def sections_of(self, file: str) -> DescribedSections:
        """The sections of file, a document that describes the domain, as an edit reads them."""
        return DescribedSections(file, self._text_of(file))

    def context_folder(self, context: Node) -> str | None:
        """The folder of context's code, by its path from the root: the one its own file marks, else the one the module
        line of its heading names; none for a context with neither."""
        file = PurePosixPath(_posix(context.source.file))
        if file.as_posix().endswith(BOUNDED_CONTEXT_MARKER.as_posix()):
            return file.parent.parent.as_posix()
        place = self.document_place(context)
        document = self.domain_documents.of(place.file) if place is not None else None
        described = next((each for each in document.map.every_context if document.written.of_context(each)[0] == place.line), None) if document is not None else None
        return _module_folder(document, described) if described is not None else None

    def files_linking(self, document: str) -> list[str]:
        """Each bounded context's own file an edit of document may write, by its path from the root."""
        return [path.relative_to(self.root).as_posix() for path in ContextFileLinks(self, document).files]

    def _context_heading(self, context: Node) -> Location | None:
        """The lines of the heading at context's path in the first document held that heads it; none when none does."""
        for held in self.domain_documents.held:
            document = self.domain_documents.of(held.relative)
            line = _written_sections(document).get(context.path, (None,))[0] if document is not None else None
            if line is not None:
                start, end = next((lines for each in document.map.every_context if (lines := document.written.of_context(each))[0] == line), (line, line))
                return Location(document.relative, start, end)
        return None

    def leaving_document(self, aggregates: list[Node], file: str) -> list[str]:
        """Before the sections of aggregates are taken out of file: drop each building block under them that another
        document describes, and answer each other document that heads one of them, whose read (``sections_read_again``)
        then makes the aggregate of what it says."""
        index = self.in_graph.edge_index
        for block in [each for aggregate in aggregates for each in index.direct_children(aggregate) if each.type in BLOCK_KINDS]:
            if _posix(block.source.file) != file and self.describes_the_domain(self.root / block.source.file):
                MovedInGraph(self.in_graph, _posix(block.source.file)).removed(block.path)
        return [each for each in dict.fromkeys(each for aggregate in aggregates for each in self.documents_heading(aggregate, [aggregate.path])) if each != file]

    def sections_read_again(self, file: str, cards: set[str] | None = None) -> None:
        """Have the graph hold what file, a document that describes the domain, now says of its sections and of what
        joins them, once an edit wrote it: each section's lines, the types and calls its cards name, its context
        mappings and the events its event map lists, as a read of the document gives them (*_DescribedDomain*
        ``read_again``). Every section still written stays the node it was; each block whose path is among cards, those
        the edit wrote other members on, holds the members its card now declares."""
        self.graph.file_texts.write_held()
        document = self.domain_documents.of(file)
        if document is not None:
            _DescribedDomain(self, _ContextFolders(), _LinkedAggregates(), [document]).read_again(cards or set())
            # A document whose nodes were all dropped first is a file made anew, which keeps its headings as a read does.
            self.graph.documents.keep_sections_where_none([each for each in (self.in_graph.file_node(file),) if each is not None])
            self._links_read_again()
            self.ids_as_read(file)

    def ids_as_read(self, file: str, renamed: Node | None = None, name: str = "") -> None:
        """Give each section of file, a document that describes the domain, the id a read of it gives it, once an edit
        made a name two aggregates share, or one of them alone again; before a rename, as if renamed were called name
        (*SectionIds*)."""
        SectionIds(self.in_graph, _posix(file)).as_read(renamed, name)

    def _links_read_again(self) -> None:
        """Link each repository to the root it keeps and each root to those its code links to, once the types the cards
        name were read again."""
        _WorkingCopyRead(self, _DomainClasses(None)).blocks_linked_again()

    def nodes_answering_facts_of(self, other: Node) -> list[Node]:
        """The building blocks that are other (``isA``), a class, whose facts each answers as its own: a block read now
        asks its class, a block kept as a plain node holds a copy that its next read renews (``_renew_kept_blocks``)."""
        return [edge.parent for edge in self.in_graph.edge_index.reaching(other) if edge.kind == "isA" and edge.parent.type in BLOCK_KINDS]

    def block_retyped(self, block: Node, kind: str | None) -> None:
        """Make block, a building block read from code, kind, the building block its class's stereotypes now name, as a
        read of the code makes it once an edit changed them: held by kind and the id kind gives it, and held by its
        aggregate as its root or as one of its parts. A block already of kind, or whose class's stereotypes name none,
        is left as it is."""
        if kind is not None and kind != block.type:
            _AggregateBlocks(self).retyped(block, kind)

    @cached_property
    def domain_documents(self) -> "DomainDocuments":
        """The documents that describe the domain, as the last read read them, by path from the root."""
        return DomainDocuments(self)

    def reads_model_document(self, file: Path) -> bool:
        """A domain model in a ``.context`` folder, ``domain-model.md``, which DDD reads in its own markdown format."""
        return self._is_context_document(file, DOMAIN_MODEL_NAMES)

    def fidelities_shown(self, node: Node) -> dict[str, str]:
        """The files a node is written in, at their fidelities, and for a bounded context the bounded-context map that
        heads it after another document headed it first, at the fidelity that creates a bounded context: the map is a
        markdown document like the domain model, and a node keeps one place for each format. The drawio and whiteboard
        rendered beside each such document are at the document's fidelity (*DrawnDocuments*)."""
        shown = super().fidelities_shown(node)
        mapped = str(node.data.get(CONTEXT_MAP_FACT) or "") if node.type == "BoundedContext" else ""
        if mapped:
            shown.setdefault(mapped, self.creating_fidelity(node))
        if not self.in_graph.source_root:
            return shown
        if self._drawn is None:
            self._drawn = DrawnDocuments(self.root)
        drawings = {drawing: fidelity for file, fidelity in shown.items() for drawing in self._drawn.beside(file)}
        return {**drawings, **shown}

    def holds_none_of_its_model(self, file: Path) -> bool:
        """Whether file is code Clean Engineering read classes from in which DDD found no building block: the graph read
        it, so whether it is DDD's is the graph's to say."""
        code, own = self._read_files()
        if not code:
            return False
        named = Path(file)
        # A path that is already one of the files read is its own resolved path, so the disk is asked only for the rest:
        # a listing asks this of each of thousands of files.
        resolved = named if named in code else whole_path(named)
        return resolved in code and resolved not in own

    def claims_among(self, files: list[Path]) -> list[Path]:
        """The files among files that are DDD's, as the knowledge graph holds them: a file DDD read a node from, such as
        a domain model or code declaring a building block, or one the graph placed at a DDD fidelity, such as the drawing
        beside a domain model. A file the graph has not read yet, written since its read, changed on the session's branch
        or, on a graph opened by names, behind no node opened yet, is DDD's when it is behind an aggregate the graph
        holds, in the folder of its code (``files_behind``). Nothing is decided from a file's text, and nothing is read
        for the answer: a listing names thousands of files, and reading them held the graph from the edits that wait on
        it, so a page filtering on DDD and the roots a ticket proposes say what the graph says now."""
        resolved = [whole_path(file) for file in files]
        ddd, placed = self._read_files()[1], self._placed_files()
        known = [path in ddd or path in placed for path in resolved]
        unread = {path for path, kept in zip(resolved, known) if not kept and not self._has_read(path)}
        behind = self._behind_aggregates() if unread else set()
        return [file for file, path, kept in zip(files, resolved, known) if kept or (path in unread and path in behind)]

    def _behind_aggregates(self) -> set[Path]:
        """The files behind each aggregate the graph holds, each absolute: the document it was read from and the code of
        its folder."""
        if self.in_graph is None:
            return set()
        return {path for node in self.in_graph.nodes("Aggregate") for path in self.files_behind(node)}

    def _has_read(self, file: Path) -> bool:
        """Whether the graph has read file: a practice read a node from it, the graph placed it, the graph's manifest of
        the files its last whole read read names it, or this reading already read it into the graph as it is now."""
        read = self._read_files()
        if file in read[0] or file in read[1] or file in self._placed_files():
            return True
        manifest = self.graph.manifest if self.graph is not None else None
        if manifest is not None and manifest.project in file.parents:
            return manifest.file_key.state_of(file.relative_to(manifest.project).as_posix()) is not None
        return False

    def _placed_files(self) -> set[Path]:
        """The files the graph placed at a DDD fidelity, as whole paths, worked out once for each read."""
        if self._placed is not None:
            return self._placed
        root = Path(self.in_graph.source_root) if self.in_graph is not None and self.in_graph.source_root else None
        self._placed = {whole_path(file) for file in self.files} if root is not None else set()
        return self._placed

    def _read_files(self) -> tuple[set[Path], set[Path]]:
        """The files Clean Engineering read nodes from, and those DDD read nodes from, worked out once for each read."""
        if self._read is not None:
            return self._read
        clean = self.graph.practices.loaded(CleanEngineering) if self.graph is not None else None
        code, own = _files_of_nodes([clean.reading if clean is not None else None, self])
        self._read = (code, own)
        return self._read

    def is_context_map(self, file: str) -> bool:
        """Whether file, a path, is a bounded-context map in a ``.context`` folder."""
        return self._is_context_document(Path(file), CONTEXT_MAP_NAMES)

    def describes_the_domain(self, file: Path) -> bool:
        """Whether file is a document DDD reads contexts and aggregates from: a domain model or the bounded-context
        map, in a ``.context`` folder."""
        return self._is_context_document(file, (*DOMAIN_MODEL_NAMES, *CONTEXT_MAP_NAMES))

    def _is_context_document(self, file: Path, words: tuple[str, ...]) -> bool:
        name = file.name.lower()
        return file.parent.name == _CONTEXT_FOLDER and file.suffix == ".md" and any(word in name for word in words)

    def own_graph_checks(self) -> dict:
        """DDD's own graph rules, then the rules of the practice it extends, whose part it holds."""
        extended = self.practice.working_set.extended
        return {**super().own_graph_checks(), **(extended.reading.graph_checks if extended is not None else {})}

    def may_read(self, files: list[Path]) -> bool:
        """Whether a read of files may change what the practice holds, told by each file's name and place without
        listing its candidate files: a folder; or, under the folders it reads, a bounded context's document, a domain
        model or a bounded-context map. Its classes come from Clean Engineering's reading of code, which it reads after,
        so a code file reaches it through that practice; a drawing beside a document it reads is read when asked for, once
        written since (``drawings``). Any other document in a ``.context``, such as a story map or a session's
        grill-answers.md, it reads none of (#140)."""
        return any(Path(file).is_dir() or (self.reads(file) and self._may_read_file(Path(file))) for file in files)

    def _may_read_file(self, file: Path) -> bool:
        return file.parts[-2:] == BOUNDED_CONTEXT_MARKER.parts or self.describes_the_domain(file)

    def candidate_files(self, root: Path) -> list[Path]:
        """Every document in a ``.context`` under root: each bounded context's ``bounded-context.md``, the domain models
        and bounded-context maps, and the module cards whose words are facts of each context and aggregate. Its classes
        come from Clean Engineering's reading of the code, whose files that practice names."""
        return context_documents(root)

    def files_of_names(self) -> list[Path]:
        """Each document that names a bounded context or an aggregate: a folder's bounded-context file, the domain models
        and the bounded-context maps."""
        return [path for path in context_documents(self.root) if path.name == BOUNDED_CONTEXT_MARKER.name or self.describes_the_domain(path)]

    def files_behind(self, node: Node) -> list[Path]:
        """The file node was read from and, for an aggregate, the code files of its folder (``_code_folder``), as Clean
        Engineering names that folder's files: the code an edit of the aggregate or of a block in it writes too, so a
        graph opened by names reads that code before the edit, as a read of the whole working copy would have."""
        read_from = super().files_behind(node)
        if node.type != "Aggregate":
            return read_from
        folder = self._code_folder(node)
        held = self._domain_classes.folder_node(folder) if folder is not None else None
        if held is None:
            return read_from
        return sorted({*read_from, *held.practice.reading.files_behind(held)})

    def files_toward(self, node: Node, below: str) -> list[Path]:
        """What node holds (``files_behind``) and, for a bounded context an edit names itself, the code of each
        aggregate in it: a context's rename writes the lines that name it in that code, and its removal is refused
        while that code declares its classes."""
        behind = super().files_toward(node, below)
        if below or node.type != "BoundedContext":
            return behind
        held = [each for each in self.in_graph.nodes("Aggregate") if each.path.startswith(f"{node.path}/")]
        return sorted({*behind, *(file for each in held for file in self.files_behind(each))})

    def _code_folder(self, aggregate: Node) -> Path | None:
        """The folder of aggregate's code: the one it was read from, else the one at its path, or of its name in its
        context's folder, which may be called otherwise than the context, else the one at a path or of a name it had
        before, until its rename or its move is written there (``ChangeLog.former_paths``); none when there is none."""
        former = [path for path in self.graph.changes.former_paths(self.practice.key, aggregate.path) if not self.in_graph.nodes_at_path(path)]
        names = [Name(aggregate.name), *(Name(path.rpartition("/")[2]) for path in former)]
        context = self.in_graph.edge_index.direct_parent(aggregate)
        beside = self.context_folder(context) if context is not None and context.type == "BoundedContext" else None
        named = [f"{beside}/{part}" for part in dict.fromkeys(part for name in names for part in (name.kebab, name.snake))] if beside is not None else []
        folders = (whole_path(self.root / place) for place in (aggregate.source.file, aggregate.path, *named, *former))
        return next((folder for folder in folders if folder.is_dir()), None)

    def read_with(self, files: list[Path]) -> list[Path]:
        """The domain documents a refresh of files reads again with them: each document that describes an aggregate whose
        folder holds one of files and that only the document holds yet, as a graph opened by names holds it before its
        code is read. Read together, the document's cards join the blocks the code declares, as a read of the whole
        working copy joins them; an aggregate its folder already holds names none, so a refresh of known code reads no
        document that stands as the graph read it. One that changed since is read with every refresh that reaches DDD,
        which takes each block's lines from the documents as they are now (card 9e638dacde0f)."""
        if self.in_graph is None:
            return []
        root = whole_path(self.root)
        changed = set(self._documents_changed(files)) - set(files)
        folders = {file.parent for file in files if file.is_relative_to(root) and Format.from_extension(file.suffix).is_code}
        if not folders:
            return sorted(changed)
        described = [each for each in self.in_graph.nodes("Aggregate") if each.source is not None and self.describes_the_domain(self.root / each.source.file)]
        documents = {whole_path(self.root / each.source.file) for each in described if root / each.path in folders or self._code_folder(each) in folders}
        return sorted(changed | documents - set(files))

    def _documents_changed(self, files: list[Path]) -> list[Path]:
        """Each document that describes the domain and changed since the graph read it, when a refresh of files reaches
        this practice, itself or through the classes it reads."""
        extended = self.practice.working_set.extended
        manifest = self.graph.manifest
        if manifest is None or not (self.may_read(files) or extended is not None and extended.reading.may_read(files)):
            return []
        kept = (manifest.project / name for name in manifest.file_key.paths if name.endswith(".md") and f"{_CONTEXT_FOLDER}/" in name)
        return self.changed_since_read(path for path in kept if self.describes_the_domain(path) and self.reads(path))

    def read_working_copy(self) -> None:
        """Read the practice's folder; a folder not written yet, such as a session's code root, holds no contexts.
        Bounded contexts come from the folders that hold ``.context/bounded-context.md``, aggregates from the folders
        that hold domain classes, and building blocks from the classes Clean Engineering read, each seen through the DDD
        stereotype its declaration or name gives it."""
        self._drawn = None
        self._read = None
        self._placed = None
        if not self.root.is_dir():
            return
        with schema_sync_paused():
            report_progress("ddd · bounded contexts")
            _WorkingCopyRead(self, self._domain_classes).read()

    @property
    def _domain_classes(self) -> "_DomainClasses":
        """The classes the Clean Engineering practice DDD builds its building blocks from, when this graph holds it open;
        none in a graph without it, such as a session that works on DDD with Clean Engineering turned off."""
        extended = self.practice.working_set.extended
        clean = None if extended is None else self.graph.practices.loaded(type(extended))
        return _DomainClasses(clean.reading.in_graph if clean is not None else None)

    def documents_heading(self, node: Node, paths: list[str]) -> list[str]:
        """Each document that describes the domain and heads every one of paths, contexts or aggregates, node among
        them, as a read joins the headings of two documents at one path into one node (*_HeadingKeys*): the document of
        node's place, the bounded-context map node or a context around it was headed in too (``CONTEXT_MAP_FACT``), and
        each document the last read held. A node keeps one place for each format, so the domain model and the map that
        both head it are found here, and an edit of its section is written in both."""
        place = self.document_place(node)
        files = [_posix(place.file)] if place is not None else []
        held: Node | None = node
        while held is not None and held.type in ("BoundedContext", "Aggregate"):
            files.append(_posix(str(held.data.get(CONTEXT_MAP_FACT) or "")))
            held = self.in_graph.edge_index.direct_parent(held)
        files += [document.relative for document in self.domain_documents.held]
        documents = [document for file in dict.fromkeys(files) if file and (document := self.domain_documents.of(file)) is not None]
        return [document.relative for document in documents if all(path in _written_sections(document) for path in paths)]

    def documents_take(self, node: Node, files: list[str], edit: "Callable[[DescribedSections], None]") -> bool:
        """Whether each of files, documents that head node (``documents_heading``), takes edit as ``document_edited``
        writes it: the edit made on a copy of each document's map, and each line it changes found where the render
        places it, writing no line, so an edit of several documents is checked in every one before any is written. An
        edit a document refuses raises its refusal here, before any line is written."""
        for file in files:
            lines, before, edited = self._document_edit(node, file, edit)
            if RenderedOver(before, lines.text).edits(edited.lines) is None:
                return False
        return True

    def _document_edit(self, node: Node, file: str, edit: "Callable[[DescribedSections], None]") -> "tuple[NodeLines, list[str], DescribedSections]":
        """edit made on the map DDD's markdown format reads from file, with nothing written: the document's lines, the
        map's render before the edit, and the map edited."""
        texts = self.graph.file_texts
        lines = NodeLines(node, texts, Location(file, 1, max(1, len(texts.of(self.root / file)))))
        edited = DescribedSections(file, "\n".join(lines.text))
        before = edited.lines
        edit(edited)
        return lines, before, edited


class _DomainClasses:
    """The classes Clean Engineering read from code, seen by the folders that hold them: which folders hold a domain,
    which classes are building blocks, and which production classes are none. Without Clean Engineering open in the
    graph there are no classes; a folder where a class carries a DDD stereotype holds a domain. A class Clean
    Engineering read from its own model document is no building block: DDD reads the domain's design from its own
    domain model documents."""

    def __init__(self, classes: PracticeNodes | None) -> None:
        self._classes = classes
        # The project's test code, as Clean Engineering's reading tells it; none without Clean Engineering, and no class.
        self._test_code = classes.practice.reading.test_code if classes is not None else None
        # Clean Engineering's module or package node of each folder, read once when first asked for.
        self._folder_nodes: dict[Path, Node] | None = None
        every = [cls for cls in classes.nodes("OoadClass") if not cls.has_fact(DESCRIBED_FACT)] if classes is not None else []
        self._every = every
        self._names = {cls.name for cls in every}
        self._stereotyped_folders = {folder_of(cls.source.file) for cls in every if kind_named_by(cls.get_fact("stereotypes") or [])}

    def read_now(self) -> list[Node]:
        """The production classes Clean Engineering read in this pass: a class in a spec, a test folder, or test
        support is never a domain building block, whatever its name."""
        if self._classes is None:
            return []
        read_now = self._classes.nodes_read_now("OoadClass")
        return [cls for cls in read_now if not self._test_code.is_test_code(cls.source.file) and not cls.has_fact(DESCRIBED_FACT)]

    def holds_a_domain(self, folder: str) -> bool:
        return folder in self._stereotyped_folders

    def folder_node(self, folder: Path) -> Node | None:
        """The node Clean Engineering holds for folder: its Module when the folder has a module card, else its Package
        when it holds only source; none for a folder it read nothing from, or without Clean Engineering."""
        if self._classes is None:
            return None
        if self._folder_nodes is None:
            root = whole_path(self._classes.source_root)
            held = [node for kind in ("Package", "Module") for node in self._classes.nodes(kind)]
            self._folder_nodes = {whole_path(root / node.source.file): node for node in held if node.source is not None and node.source.file}
        return self._folder_nodes.get(whole_path(folder))

    def block_of(self, tactical: TacticalClass, in_domain: bool) -> tuple[TacticalClass, str] | None:
        """The class with the building-block kind it is: its stereotype's, or in a folder that holds a domain the one
        its name says, reading every class Clean Engineering holds so a root is named by its repository whichever file
        holds the repository; none for a class that is no building block."""
        kind = tactical.inferred_kind(self._names) if in_domain else tactical.kind()
        return (tactical, kind) if kind is not None else None

    def bare_in(self, folder: str, ddd_nodes: list[Node]) -> list[str]:
        """The production classes in folder that are no building block DDD holds there: the classes its aggregate's rule
        reports, by name. Sorted, so a refresh that restores some classes and reads others gives the fact a fresh build
        gives."""
        blocks = {block.name for block in ddd_nodes if block.type in BLOCK_KINDS and folder_of(block.source.file) == folder}
        return sorted(cls.name for cls in self._every if folder_of(cls.source.file) == folder and cls.name not in blocks and self._is_domain_class(cls))

    def _is_domain_class(self, cls: Node) -> bool:
        """A production class of the domain: not a private one (`_module`, which holds a file's functions, or a helper
        named with `_`), not test code, not a React screen module's, not one marked as another system's, and not one
        its name says is no building block (a tier's `VoucherNode`, a `VoucherClient`)."""
        file = cls.source.file
        return not (
            cls.name.startswith("_") or self._test_code.is_test_code(file) or file.lower().endswith(_SCREEN_MODULE) or marks_another_system(cls.get_fact("stereotypes") or [])
            or named_as_no_building_block(cls.name)
        )


class _ContextFolders:
    """The bounded contexts read so far, each by the folder that holds it, from the practice's root: `.` for the whole
    folder's."""

    def __init__(self) -> None:
        self._by_folder: dict[str, Node] = {}

    def add(self, folder: str, context: Node) -> None:
        self._by_folder[folder] = context

    def at(self, folder: str) -> Node:
        return self._by_folder[folder]

    def around(self, folder: str) -> Node | None:
        """The innermost bounded context whose folder holds folder; the whole folder's context when one marks it."""
        holding = [candidate for candidate in self._by_folder if candidate == "." or folder == candidate or folder.startswith(candidate + "/")]
        innermost = max(holding, key=lambda candidate: 0 if candidate == "." else len(candidate), default="")
        return self._by_folder.get(innermost) or self._by_folder.get(".")


class _LinkedAggregates:
    """The aggregates each bounded context's own file names as links to their headings in a domain model. A link says
    which aggregate the context means by the heading it opens, so a context that writes links holds exactly the
    aggregates its links open."""

    def __init__(self) -> None:
        # Each link with the context that writes it and the document it opens, named from the practice's root.
        self._written: list[tuple[Node, AggregateLink, str]] = []

    def add(self, context: Node, file: str, links: list[AggregateLink]) -> None:
        """Hold the links the context's file, at file from the practice's root, writes."""
        folder = folder_of(file)
        self._written.extend((context, link, posixpath.normpath(posixpath.join(folder, link.file))) for link in links)

    def written_by(self, context: Node) -> bool:
        return any(writer is context for writer, _link, _document in self._written)

    def opening(self, document: "_DomainDocument", start: int) -> tuple[Node, AggregateLink] | None:
        """The link that opens the heading at line start of document, with the context that writes it; none when no
        link does."""
        found = ((context, link) for context, link, opened in self._written if opened == document.relative and document.line_anchored(link.anchor) == start)
        return next(found, None)


class _WorkingCopyRead:
    """One read of the practice's folder into its part of the graph: the bounded contexts its folders mark, the
    aggregates its folders hold with their building blocks, the links between the blocks, and each context mapping."""

    def __init__(self, reading: DddReading, domain: _DomainClasses) -> None:
        self._reading = reading
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._root = reading.root
        self._domain = domain
        self._contexts = _ContextFolders()
        self._links = _LinkedAggregates()
        self._blocks = _AggregateBlocks(reading)

    def read(self) -> None:
        """Bounded contexts come from the folders that mark one and from the headings of the documents that describe the
        domain, a folder and a heading at one path the one context; with neither, the whole folder is one."""
        documents = self._context_documents()
        marked = self._bounded_contexts(documents)
        self._hold_documents(documents)
        described = _DescribedDomain(self._reading, self._contexts, self._links)
        self._read_contexts(marked)
        if not described.read_contexts() and not marked:
            self._read_contexts([(".", self._unmarked_context(), ".")])
        held_before = {aggregate.source.file for aggregate in self._in_graph.nodes("Aggregate")}
        members = self._members_by_folder(bool(marked))
        for folder, held in sorted(members.items()):
            self._read_aggregate_folder(folder, held)
        self._renew_bare_classes(set(members))
        self._place_folder_aggregates()
        self._order_folder_aggregates(held_before)
        described.read()
        self._renew_kept_blocks()
        self._link_blocks()
        self._map_contexts(marked)
        self._join_folders()

    def _join_folders(self) -> None:
        """Join each bounded context and each aggregate a folder holds to the Clean Engineering module or package of
        that folder (``isA``), as a building block is joined to its class: they are read from one folder and stay two
        nodes. One a document describes, which no folder holds, is joined to none."""
        for node in [*self._in_graph.nodes("BoundedContext"), *self._in_graph.nodes("Aggregate")]:
            folder = self._folder_held_by(node)
            held = self._domain.folder_node(folder) if folder is not None else None
            if held is not None:
                self._graph.edges.relate("isA", node, held)

    def _folder_held_by(self, node: Node) -> Path | None:
        """The folder a bounded context or an aggregate was read from: the folder its source names, or the one whose
        ``.context/bounded-context.md`` marks the context; none for one read from a document's heading."""
        named = self._root / node.source.file
        if named.is_dir():
            return named
        if named.is_file() and PurePosixPath(node.source.file).as_posix().endswith(BOUNDED_CONTEXT_MARKER.as_posix()):
            return named.parent.parent
        return None

    def _context_documents(self) -> list[Path]:
        """Every markdown document in a folder's ``.context`` under the folders the practice takes files from, as the
        scan of the working copy kept from the last read lists them, with the files the read under way names (*KeptScans*):
        a refresh naming only files walks no folder. Walking every folder of this repository on each check, about 1,800
        of them, took half a second of a one-file check, and each listing waited behind every busy call on the server
        (cards d474a5501e07 and e4d0abf2ac40)."""
        scope, scans = self._reading.scope, KeptScans.of(self._graph)
        found = (file for top in scope.roots(self._root) for file in scans.files(scope, top, {".md"}, entering_context=True))
        return [file for file in found if _CONTEXT_FOLDER in file.parts]

    def _bounded_contexts(self, documents: list[Path]) -> list[tuple[str, BoundedContext, str]]:
        """Each folder that holds ``.context/bounded-context.md`` among documents, the ``.context`` documents of the
        practice's folders, is a bounded context, read by the DDD model: the folder, the context, and its file. A
        ``.context`` inside another marks none."""
        markers = [file for file in documents if self._marks_a_context(file)]
        return sorted((self._bounded_context(marker.parent.parent, marker) for marker in markers), key=lambda item: item[0])

    def _marks_a_context(self, file: Path) -> bool:
        """Whether file is a folder's ``.context/bounded-context.md``, the folder in no ``.context`` itself."""
        if file.name != BOUNDED_CONTEXT_MARKER.name or file.parent.name != _CONTEXT_FOLDER:
            return False
        return _CONTEXT_FOLDER not in PurePosixPath(self._from_root(file)).parts[:-2]

    def _bounded_context(self, folder: Path, marker: Path) -> tuple[str, BoundedContext, str]:
        context = BoundedContext(sequential_order=1)
        context.load_context_folder(folder)
        return ("." if folder == self._root else self._from_root(folder), context, self._from_root(marker))

    def _unmarked_context(self) -> BoundedContext:
        """The one bounded context of a folder where no folder marks a context: the whole folder."""
        context = BoundedContext("bounded context", 1)
        context.source_facts.load_folder(self._root)
        return context

    def _read_contexts(self, found: list[tuple[str, BoundedContext, str]]) -> None:
        """Each bounded context by its folder, under the context of the folder around it."""
        for rel, context, markdown in found:
            node = self._in_graph.add(context, f"ddd:BoundedContext:{rel}:{context.name}", Location(markdown, 1, context.context_file_lines))
            parent = self._contexts.around(folder_of(rel)) if rel != "." else None
            self._graph.edges.link("owns", parent or self._in_graph.root, node)
            if parent is not None:
                self._graph.edges.relate("belongsTo", node, parent)
            self._contexts.add(rel, node)
            self._links.add(node, markdown, context.aggregate_links)

    def _members_by_folder(self, marked: bool) -> dict[str, list[tuple[TacticalClass, str]]]:
        """The production classes the Clean Engineering practice read now, by folder, each building block among them
        with its kind; a folder whose classes read now are none of them holds an empty list. A class's DDD stereotype
        always names its kind. Its name names one only in a folder that holds a domain: one a marked bounded context
        covers, or one where a class carries a DDD stereotype; elsewhere a name such as `AgentOperation` or
        `MarkdownRepository` says nothing about the business. A refresh reads only the files it names, and the building
        blocks of every other class stay as DDD built them before. A class outside the folders the practice takes files
        from is none of them."""
        members: dict[str, list[tuple[TacticalClass, str]]] = {}
        taken_from = self._reading.folders_taken_from
        for cls in self._domain.read_now():
            if not lies_under(self._root / cls.source.file, taken_from):
                continue
            folder = folder_of(cls.source.file)
            in_domain = self._domain.holds_a_domain(folder) or (marked and self._contexts.around(folder) is not None)
            block = self._domain.block_of(TacticalClass(cls), in_domain)
            members.setdefault(folder, []).extend([block] if block else [])
        return members

    def _read_aggregate_folder(self, folder: str, held: list[tuple[TacticalClass, str]]) -> None:
        """The aggregate a folder holds, made from its building blocks when it holds some, and the production classes in
        it that are none."""
        aggregate = self._aggregate(folder, held) if held else self._in_graph.node(self._aggregate_id(folder))
        if aggregate is not None:
            aggregate.set_fact("bare_classes", self._domain.bare_in(folder, self._in_graph.nodes()))

    def _renew_bare_classes(self, read: set[str]) -> None:
        """Give each aggregate a refresh kept, of a folder whose classes were not read now, the classes of its folder
        that are no building block as the folder holds them now: a refresh of a file deleted from the folder reads no
        class of it, yet the deleted file's classes are gone from it."""
        for aggregate in self._in_graph.nodes("Aggregate"):
            folder = aggregate.source.file
            if folder not in read and (self._root / folder).is_dir():
                aggregate.set_fact("bare_classes", self._domain.bare_in(folder, self._in_graph.nodes()))

    def _place_folder_aggregates(self) -> None:
        """Put each aggregate a folder holds under the bounded context around its folder now, and under no other: the
        contexts are read again on every read, and a refresh that reads no class of a folder keeps its aggregate from
        before, which a context renamed or added since must still hold."""
        for aggregate in self._in_graph.nodes("Aggregate"):
            if not (self._root / aggregate.source.file).is_dir():
                continue
            context = self._contexts.around(aggregate.source.file) or self._in_graph.root
            self._in_graph.edge_index.drop(lambda edge: self._places_elsewhere(edge, aggregate, context))
            self._graph.edges.link("owns", context, aggregate)
            self._graph.edges.relate("belongsTo", aggregate, context)

    def _order_folder_aggregates(self, held_before: set[str]) -> None:
        """Put each aggregate of a folder this read holds for the first time among the others of its context in the
        order of their folders, as a read of them all holds them: a folder an edit moved was read last."""
        edges = self._in_graph.edge_index
        for aggregate in [each for each in self._in_graph.nodes("Aggregate") if each.source.file not in held_before]:
            beside = [each for each in edges.direct_children(edges.direct_parent(aggregate)) if each.type == "Aggregate" and (self._root / each.source.file).is_dir()]
            following = next((each for each in beside if each.source.file > aggregate.source.file), None)
            if following is not None:
                edges.move_before("owns", aggregate, following)

    def _places_elsewhere(self, edge: Edge, aggregate: Node, context: Node) -> bool:
        """Whether edge puts aggregate under a bounded context, or the practice's root, other than context."""
        if edge.kind == "owns" and edge.child is aggregate:
            return edge.parent is not context and edge.parent.type in ("BoundedContext", "Practice")
        return edge.kind == "belongsTo" and edge.parent is aggregate and edge.child is not context and edge.child.type in ("BoundedContext", "Practice")

    def _hold_documents(self, documents: list[Path]) -> None:
        """Each document that describes the domain among documents, the ``.context`` documents of the practice's
        folders: the domain models first, whose aggregates hold classes, then the bounded-context maps."""
        found = [file for file in documents if self._reading.describes_the_domain(file)]
        models_first = sorted(found, key=lambda file: (not self._reading.reads_model_document(file), file))
        documents = [_DomainDocument(self._from_root(file), text_at(file)) for file in models_first]
        self._reading.domain_documents.hold(documents)

    def _aggregate(self, folder: str, members: list[tuple[TacticalClass, str]]) -> Node:
        context = self._contexts.around(folder) or self._in_graph.root
        aggregate = Aggregate(Path(folder).name, 1)
        aggregate.source_facts.load_folder(self._root / folder)
        node = self._in_graph.add(aggregate, self._aggregate_id(folder), Location(folder, 1, 1))
        self._graph.edges.link("owns", context, node)
        self._graph.edges.relate("belongsTo", node, context)
        for tactical, kind in members:
            source = tactical.oclass.source
            block = self._blocks.add(node, self._blocks.block_of(tactical, kind), Location(source.file, source.start_line, source.end_line))
            self._graph.edges.relate("isA", block, tactical.oclass)
        return node

    def _renew_kept_blocks(self) -> None:
        """Give each building block a refresh kept as a plain node, as a worker or a saved graph holds it, the facts its
        class holds now: a block read now holds its class and answers the class's facts, but a kept block holds a copy
        of them, and the code read again beside it, such as a class it calls moved to another file, changes its class's
        linked facts. The block's own facts, worked out from its class's operations, and its own places stay
        (``_OWN_BLOCK_FACTS``). Each fact is set or forgotten through the block, so a refresh's reach notes it: a worker
        answers only the nodes its reach noted as changed. A refresh renews only the blocks whose classes a reading set a
        fact on, which its reach notes (``facts_may_be_set_on``), so DDD reads no other class's facts."""
        build = self._graph.build
        kept = [node for node in self._in_graph.nodes() if node.type in BLOCK_KINDS and not isinstance(node, BuildingBlock)]
        for block in (block for block in kept if build.facts_may_be_set_on(block)):
            classes = [edge.child for edge in self._graph.edges.from_parent("isA", block)]
            if classes:
                taken = {key: value for key, value in classes[0].facts.items() if key not in _OWN_BLOCK_FACTS}
                for key in [key for key in block.data if key not in _OWN_BLOCK_FACTS and key not in taken]:
                    block.forget_fact(key)
                for key, value in taken.items():
                    if key not in block.data or block.data[key] != value:
                        block.set_fact(key, value)

    def _link_blocks(self) -> None:
        """Link the building blocks DDD holds, those read now and those it built before: each repository accesses the
        root its operations return, as the type each return names resolves in its own file or document; and each entity
        root associates with every other root whose file its code links to, after a ``// foreign`` comment or as the
        target of an integration its doc comment keeps. Each reads only edges and a block's own lines, which a block
        read back from a saved graph holds too, so a refreshed root is linked again to the blocks no file in the
        refresh holds. A block is never linked by its name."""
        blocks = [node for node in self._in_graph.nodes() if node.type in BLOCK_KINDS]
        by_class: dict[str, Node] = {}
        roots_by_file: dict[str, list[Node]] = {}
        for block in blocks:
            for edge in self._graph.edges.from_parent("isA", block):
                by_class.setdefault(edge.child.node_id, block)
            if block.type == "EntityRoot":
                roots_by_file.setdefault(block.source.file, []).append(block)
        for block in blocks:
            if block.type == "Repository":
                self._link_kept_root(block, by_class)
            if block.type == "EntityRoot":
                self._link_foreign_roots(block, roots_by_file)

    def blocks_linked_again(self) -> None:
        """Link the repositories again to the roots their operations return, in place of the links they had."""
        edges = self._in_graph.edge_index
        edges.drop_edges(list(edges.of("accesses")))
        self._link_blocks()

    def _link_kept_root(self, block: Node, by_class: dict[str, Node]) -> None:
        """The repository accesses each root an operation of it returns: through the class it is, whose operations
        Clean Engineering joined to the classes they return (``returns``), or, for one a document describes, through
        the blocks its own operations return (``returnType``)."""
        classes = [edge.child for edge in self._graph.edges.from_parent("isA", block)]
        operations = [edge.child for holder in [block, *classes] for edge in self._graph.edges.from_parent("owns", holder) if edge.child.type == "Operation"]
        for root in (root for operation in operations for root in self._roots_returned(operation, by_class)):
            self._graph.edges.relate("accesses", block, root)

    def _roots_returned(self, operation: Node, by_class: dict[str, Node]) -> list[Node]:
        """Each root operation returns: a root it returns itself, or the root block of a class it returns; for one that
        returns none, each entity it returns, which a repository should not keep (``one-repository-per-root``)."""
        returned = [edge.child for kind in ("returns", "returnType") for edge in self._graph.edges.from_parent(kind, operation)]
        blocks = [child if child.type in ("EntityRoot", "Entity") else by_class.get(child.node_id) for child in returned]
        held = [block for block in blocks if block is not None]
        return [block for block in held if block.type == "EntityRoot"] or [block for block in held if block.type == "Entity"]

    def _link_foreign_roots(self, block: Node, roots_by_file: dict[str, list[Node]]) -> None:
        """The root associates with each root declared in a file its code links to, the link's path taken from the
        root's own folder: in its lines, or in the doc comment its class keeps (``intent``), which a TypeScript class
        writes above its first line."""
        written = (block.source.text or "") + "\n" + (block.ooad_class.intent if isinstance(block, BuildingBlock) else "")
        for path in _LINKED_ROOT.findall(written):
            linked = posixpath.normpath(posixpath.join(folder_of(block.source.file), path))
            for root in roots_by_file.get(linked, []):
                if root is not block:
                    self._graph.edges.relate("associates", block, root)

    def _map_contexts(self, marked: list[tuple[str, BoundedContext, str]]) -> None:
        """Each context mapping a bounded context's file lists, under that context, and linked to the aggregates its two
        sides link to. A refresh reads every context's file again, so the mappings of a graph opened from its save are
        the ones its files list now."""
        for rel, context, markdown in marked:
            for mapping in context.mappings:
                node = self._mapping_node(mapping, self._contexts.at(rel), markdown)
                self._link_sides(node, mapping, markdown)

    def _mapping_node(self, mapping: ContextMapping, context: Node, markdown: str) -> Node:
        """The mapping on the graph, under its context, at the line of the context's file that lists it."""
        line = mapping.sequential_order
        node = self._in_graph.add(mapping, f"ddd:ContextMapping:{markdown}:{line}", Location(markdown, line, line))
        self._graph.edges.link("mappedTo", context, node)
        return node

    def _link_sides(self, node: Node, mapping: ContextMapping, markdown: str) -> None:
        """Each side to the aggregate its link names, the link's path taken from the context's file: the folder that
        holds the aggregate (`[Cart](../cart)`), or the heading that describes it in a domain model
        (`[Book](../domain-model.md#book)`). A side written in plain words links to no aggregate."""
        for side in ("local", "remote"):
            written = _LINK.search(getattr(mapping, side))
            aggregate = self._linked_aggregate(markdown, written) if written is not None else None
            if aggregate is not None:
                self._graph.edges.relate(side, node, aggregate)

    def _linked_aggregate(self, markdown: str, link: re.Match) -> Node | None:
        """The aggregate link names from the file at markdown: the one at the heading of its anchor in the document it
        names, else the one the folder it names holds."""
        target = posixpath.normpath(posixpath.join(folder_of(markdown), link.group("path"))) if link.group("path") else markdown
        aggregates = self._in_graph.nodes("Aggregate")
        if not link.group("anchor"):
            return next((node for node in aggregates if node.source.file == target), None)
        document = self._reading.domain_documents.of(target)
        line = document.line_anchored(link.group("anchor")) if document is not None else None
        return next((node for node in aggregates if line is not None and any((place.file, place.line) == (target, line) for place in node.places.values())), None)

    def _from_root(self, path: Path) -> str:
        """path as a path from the practice's root, with forward slashes."""
        return path.relative_to(self._root).as_posix()

    def _aggregate_id(self, folder: str) -> str:
        """The graph's id of the aggregate a folder holds."""
        return f"ddd:Aggregate:{folder}"


def folder_of(file: str) -> str:
    """The folder that holds file, from the practice's root, with forward slashes: `.` for a file at the root."""
    return str(PurePosixPath(file.replace("\\", "/")).parent)


class _AggregateBlocks:
    """The building blocks of the aggregates in DDD's part of the graph, each added under its aggregate."""

    def __init__(self, reading: DddReading) -> None:
        self._reading = reading

    def block_of(self, tactical: TacticalClass, kind: str) -> BuildingBlock:
        """The building block of kind the class tactical holds is, not yet in the graph."""
        return BuildingBlock(self._reading.practice, tactical, kind)

    def add(self, aggregate: Node, block: BuildingBlock, location: Location, named: str = "") -> Node:
        """block, a class's building block, at location, in the aggregate: its root, or one of its parts. Its id names
        it by its class's name, or named, what tells it from a card of that name in another aggregate."""
        kind, tactical = block.type, block.tactical
        added = self._reading.in_graph.add(block, self.id_of(kind, location.file, named or tactical.oclass.name), location)
        # The fidelity goes by what the class holds, in any format: tactics once one of its operations has a body, as
        # Clean Engineering read it at code, else the model, so a rule only tactics holds leaves a class with no bodies out.
        added.read_at(TACTICS_FIDELITY if tactical.oclass.is_read_at(CODE_FIDELITY) else MODEL_FIDELITY)
        self._reading.graph.edges.link(self.held_by(kind), aggregate, added)
        self._reading.graph.edges.relate("belongsTo", added, aggregate)
        return added

    def retyped(self, block: Node, kind: str) -> None:
        """block, a building block already in the aggregate, made kind as ``add`` makes a block of kind: held by the id
        that kind gives it in its file, and held by its aggregate by the edge that kind is held by, every other edge it
        has kept."""
        in_graph = self._reading.in_graph
        index = in_graph.edge_index
        aggregate = next((edge.parent for edge in index.of() if edge.child is block and edge.kind in ("root", "owns")), None)
        in_graph.release(block)
        block.node_id = f"ddd:{kind}:{block.node_id.removeprefix(f'ddd:{block.type}:')}"
        block.type = kind
        in_graph.hold(block)
        block.forget_rules()
        index.drop(lambda edge: edge.child is block and edge.kind in ("root", "owns"))
        if aggregate is None:
            return
        self._reading.graph.edges.link(self.held_by(kind), aggregate, block)
        after = self._read_after(block, aggregate)
        if after is not None:
            index.move_before(self.held_by(kind), block, after)

    def _read_after(self, block: Node, aggregate: Node) -> Node | None:
        """The first part of aggregate a read gives it after block, one code declares: those of its folder's code come
        first, file by file in the order each writes them; none for one a card alone describes, which its document's
        order places."""
        if block.has_fact(DESCRIBED_FACT) or not Format(next(iter(block.places), "graph")).is_code:
            return None
        place = (_posix(block.source.file), block.source.start_line)
        held = [edge.child for edge in self._reading.graph.edges.from_parent(self.held_by(block.type), aggregate) if edge.child is not block]
        return next((each for each in held if not Format(next(iter(each.places), "graph")).is_code or (_posix(each.source.file), each.source.start_line) > place), None)

    @staticmethod
    def id_of(kind: str, file: str, name: str) -> str:
        """The id of the building block of kind its class called name in file is."""
        return f"ddd:{kind}:{file}:{name}"

    @staticmethod
    def held_by(kind: str) -> str:
        """The edge an aggregate holds a block of kind by: `root` for its root, `owns` for each of its parts."""
        return "root" if kind == "EntityRoot" else "owns"


class DomainDocuments:
    """The documents that describe the domain as the reading's last read read them, by path from its root, so a drawing
    of one draws the map the graph holds of it rather than reading it again. A graph read back from a saved file reads a
    document the first time it is asked for."""

    def __init__(self, reading: DddReading) -> None:
        self._reading = reading
        self._held: dict[str, _DomainDocument] = {}
        # When each document held was last written, as it was when it was read: a document written since is read again.
        self._documents_read = DocumentsRead()

    def hold(self, documents: list["_DomainDocument"]) -> None:
        """Hold documents, the ones a read read, in place of those held before."""
        self._held = {document.relative: document for document in documents}
        self._documents_read.forget()
        for document in documents:
            self._documents_read.read(document.relative, self._reading.root / document.relative)

    @property
    def held(self) -> list["_DomainDocument"]:
        """The documents held, in the order the read held them."""
        return list(self._held.values())

    def of(self, relative: str) -> "_DomainDocument | None":
        """The document at relative, its path from the root, as the read read it; none for a file that describes no
        domain, as a domain model and the bounded-context map do (``describes_the_domain``)."""
        path = self._reading.root / relative
        if relative in self._held and not self._documents_read.is_written_since(relative, path):
            return self._held[relative]
        if not path.is_file() or not self._reading.describes_the_domain(path):
            return None
        # A document read again here was written since the read: a refresh read in a worker process hands this
        # process the document's nodes, not the map it read.
        self._documents_read.read(relative, path)
        self._held[relative] = _DomainDocument(relative, text_at(path))
        return self._held[relative]

    def paths_written_in(self, relative: str) -> set[str]:
        """The path of each context, aggregate and building block the document at relative writes; none for a file that
        describes no domain."""
        document = self.of(relative)
        return set(_written_sections(document)) if document is not None else set()


class _DomainDocument:
    """One document that describes the domain, a domain model or the bounded-context map: where it is from the
    practice's root, the map DDD's markdown format reads from it, and the lines its headings and entries sit on."""

    def __init__(self, relative: str, text: str, read: MarkdownBoundedContextMap | None = None) -> None:
        self.relative = relative
        self.map = MarkdownBoundedContextMap().parse(text) if read is None else read
        # Where each context, aggregate and card of the map is written, two of one name each at its own lines.
        self.written = SectionLines(text, self.map)
        # What the id of each aggregate and card names it by.
        self.names = SectionNames.from_map(self.map)
        # The classes of the map, each at its card's lines, which a drawing of the document draws.
        self.classes = [oclass for aggregate in self.map.every_aggregate for oclass in aggregate.classes]
        for oclass in self.classes:
            self.written.place(oclass)
        self._lines = text.splitlines()
        self._text = MarkdownText(text)

    def line_anchored(self, anchor: str) -> int | None:
        """The line of the heading a link names by anchor, as the Files app opens it; none when no heading has it."""
        found = self._text.anchored_lines(anchor)
        return found[0] if found is not None else None

    def line_of(self, entry: str, within: tuple[int, int]) -> int:
        """The first line within the lines given that opens with entry, once its indent is gone; else their first."""
        first, last = within
        found = (number for number in range(first, last + 1) if self._lines[number - 1].strip().startswith(entry))
        return next(found, first)

    @property
    def last_line(self) -> int:
        return max(1, len(self._lines))


class _DescribedDomain:
    """What the documents under the practice's root describe, read into DDD's part of the graph: the bounded contexts
    they head, each aggregate once, under its context, with a building block for each class a domain model draws, the
    context mappings their integrations write, the events their event maps list, and the edges between them. An
    aggregate a folder of the code holds, and a block the code declares in it, is the one node of that thing: it takes
    the document's place (``Node.written_at``), and only what no code holds yet is added at the document's lines."""

    def __init__(self, reading: DddReading, contexts: _ContextFolders, links: _LinkedAggregates, documents: list["_DomainDocument"] | None = None) -> None:
        self._reading = reading
        self._in_graph = reading.in_graph
        self._edges = reading.graph.edges
        self._contexts = contexts
        # The documents the read holds, domain models first (``_WorkingCopyRead._documents``).
        self._documents = reading.domain_documents.held if documents is None else documents
        self._links = links
        self._blocks = _AggregateBlocks(reading)
        # Each aggregate described, by its key (``_HeadingKeys``), and the root block a domain model draws for it.
        self._aggregates: dict[tuple[str, ...], Node] = {}
        self._roots: dict[tuple[str, ...], Node] = {}
        # The key each aggregate heading is held by, by the heading's model object.
        self._keys = _HeadingKeys()
        # The bounded context node each context heading of a document is, by the heading's model object.
        self._context_nodes: dict[int, Node] = {}
        # The context a folder marks that a heading stands at the path of, by the heading's model object.
        self._marked_headings: dict[int, Node] = {}
        # Each building block described, by the document that describes it, with the card it was read from.
        self._described: dict[str, list[tuple[Node, OoadClass]]] = {}
        # Each building block a document draws a card for that another document describes first, by that document: a type
        # may name it there.
        self._described_first_elsewhere: dict[str, list[Node]] = {}
        # Each member a card types, by the document: the member's node, the edge its type gives it, and the type written.
        self._typed: dict[str, list[tuple[Node, str, str]]] = {}
        # The event nodes a document's event map or its aggregates' lines listed, by identity.
        self._events_read: set[int] = set()

    def read_contexts(self) -> bool:
        """Hold each bounded context the documents head, once, at the first heading of it, and known by the folder its
        module line names, so code in that folder sits under it; whether the documents head any. Two headings are one
        context when they stand at one path (``_HeadingKeys``). A later document that heads a context again, such as the bounded-context map after a domain model,
        is a file the context is written in too, kept as a fact of the context (``CONTEXT_MAP_FACT``), so the graph
        places that map at the context's fidelity. A heading at the path of a context a folder marks is that context,
        which holds the contexts headed under it and takes no aggregate from the heading, since its own file says which
        it holds; a context with no file of its own is held beside those that have one."""
        seen: dict[tuple[str, ...], Node] = {}
        keys = _HeadingKeys()
        for document in self._documents:
            for described in document.map.every_context:
                key = keys.hold(document, described, heading_path(described))
                marked = self._held_at(heading_path(described), "BoundedContext")
                if marked is not None and self._marks_a_folder(marked):
                    self._marked_headings[id(described)] = marked
                    continue
                if key in seen:
                    self._map_heads_again(seen[key], document)
                else:
                    seen[key] = self._read_context(document, described)
                self._context_nodes[id(described)] = seen[key]
        return bool(seen)

    def _marks_a_folder(self, context: Node) -> bool:
        """Whether context is read from the own file of the folder it marks."""
        return PurePosixPath(_posix(context.source.file)).match(BOUNDED_CONTEXT_MARKER.as_posix())

    def _map_heads_again(self, context: Node, document: _DomainDocument) -> None:
        """Keep document, a bounded-context map heading context after another document headed it first, as the map the
        context is written in too."""
        if self._reading.is_context_map(document.relative) and not context.data.get(CONTEXT_MAP_FACT):
            context.set_fact(CONTEXT_MAP_FACT, document.relative)

    def context_added(self, document: _DomainDocument, described: BoundedContext, parent: Node) -> Node:
        """The bounded context described, just put in document under parent, the context it is part of or the practice's
        root, read as a read of the whole document reads it, with each aggregate it heads."""
        self._context_nodes[id(described.parent)] = parent
        node = self._context_nodes[id(described)] = self._read_context(document, described)
        for aggregate in described.aggregates:
            self.aggregate_added(document, aggregate, node)
        return node

    def _read_context(self, document: _DomainDocument, described: BoundedContext) -> Node:
        """The context at the document's section for it, under the context it is part of when the document heads that
        one, else under the practice's root."""
        context = BoundedContext(described.name, described.sequential_order)
        context.owner = described.owner
        location = Location(document.relative, *document.written.of_context(described))
        node = self._in_graph.add(context, f"ddd:BoundedContext:{document.relative}:{name_of_context(described)}", location)
        parent = self._context_nodes.get(id(described.parent)) or self._marked_headings.get(id(described.parent))
        self._edges.link("owns", parent or self._in_graph.root, node)
        if parent is not None and parent is not self._in_graph.root:
            self._edges.relate("belongsTo", node, parent)
        module = _module_folder(document, described)
        if module is not None:
            self._contexts.add(module, node)
        return node

    def read(self) -> None:
        """Once the contexts and the code's aggregates are read: the aggregates the documents describe, then the edges
        between what they describe."""
        for document in self._documents:
            for described in document.map.every_aggregate:
                key = self._keys.hold(document, described, heading_path(described))
                if key not in self._aggregates:
                    self._aggregates[key] = self._read_aggregate(document, described)
                else:
                    self._read_blocks_of_this_alone(document, self._aggregates[key], described)
        self._read_relations()

    def _read_blocks_of_this_alone(self, document: _DomainDocument, aggregate: Node, described: Aggregate) -> None:
        """Under aggregate, which another document describes first, each building block only document draws a card for,
        at that card; a block the first describes too is the node it made of it, and a second root none."""
        for card, block in self._cards_with_blocks(aggregate, described):
            if block is None or self._reading.document_place(block) is None:
                if not (block is None and self._is_second_root(aggregate, described, card)):
                    self.block_added(document, aggregate, described, card)
            elif not _is_written_in(block, document.relative):
                self._described_first_elsewhere.setdefault(document.relative, []).append(block)

    def _cards_with_blocks(self, aggregate: Node, described: Aggregate) -> list[tuple[OoadClass, Node | None]]:
        """Each card of described, with the building block aggregate holds at its path."""
        held = {child.local_name: child for child in self._in_graph.edge_index.direct_children(aggregate) if child.type in BLOCK_KINDS}
        return [(card, held.get(Name(card.name).kebab)) for card in described.classes]

    def _is_second_root(self, aggregate: Node, described: Aggregate, card: OoadClass) -> bool:
        """Whether card draws a root for aggregate, which has one."""
        kind = TacticalClass(card).inferred_kind([each.name for each in described.classes])
        return kind == "EntityRoot" and bool(self._edges.from_parent("root", aggregate))

    def _read_relations(self) -> None:
        """The edges between what the documents describe: what each card types and calls, each integration and each
        event."""
        self._relate_blocks()
        for document in self._documents:
            self._read_integrations(document)
            self._read_events(document)

    def read_again(self, cards: set[str]) -> None:
        """Have the graph hold the sections the documents now write and the edges between them: a section written anew is
        added, one no longer written is dropped, and each other context, aggregate, building block and event stays the
        node it was, at its lines now."""
        files = {document.relative for document in self._documents}
        for document in self._documents:
            self._sections_matched(document, cards)
        holders = self._mappings_dropped(files)
        with schema_sync_paused():
            for document in self._documents:
                self._hold_sections(document)
            # An event code declares sits at its class, and at its line of the document among its other places.
            events = [node for node in self._in_graph.nodes("DomainEvent") if any(_posix(place.file) in files for place in (node.source, *node.places.values()))]
            self._in_graph.edge_index.drop_edges([edge for node in events for kind in ("producer", "consumers") for edge in self._edges.from_parent(kind, node)])
            self._read_relations()
        self._dropped([node for node in events if id(node) not in self._events_read and _posix(node.source.file) in files and not node.has_fact(DESCRIBED_FACT)])
        for document in self._documents:
            self._placed_in_order(document)
        for node in self._in_graph.nodes("ContextMapping"):
            parent = self._edges.direct_parent(node)
            holders[id(parent)] = parent
        for file in files:
            MovedInGraph(self._in_graph, file).kept_as_read(list(holders.values()))
            self._contexts_held_first(file)

    def _contexts_held_first(self, file: str) -> None:
        """Have the File node of file hold its contexts before every other node, each in the order of its lines, as a
        read of the document holds them: it reads every context before the aggregates under them."""
        held = self._in_graph.file_node(file)
        if held is None:
            return
        index = self._in_graph.edge_index
        nodes = [edge.child for edge in index.from_parent("holds", held)]
        ordered = sorted(nodes, key=lambda node: node.type != "BoundedContext")
        for at in range(len(ordered) - 2, -1, -1):
            index.move_before("holds", ordered[at], ordered[at + 1])

    def _placed_in_order(self, document: _DomainDocument) -> None:
        """Have each context, aggregate and building block document writes follow, among what its parent holds, the
        sections written before it, the contexts before the aggregates, as a read of the document orders them."""
        index = self._in_graph.edge_index
        following: dict[int, Node] = {}
        for path in reversed(_written_sections(document)):
            node = next((each for each in self._in_graph.nodes_at_path(path) if _posix(each.source.file) == document.relative), None)
            edge = index.direct_edge(node) if node is not None else None
            if edge is None or edge.kind != "owns":
                continue
            after = following.get(id(edge.parent))
            if node.type == "BoundedContext" and (after is None or after.type == "Aggregate"):
                # A read holds every nested context before the aggregates, those only code declares among them.
                after = next((each.child for each in index.from_parent("owns", edge.parent) if each.child.type == "Aggregate"), after)
            if after is not None:
                index.move_before(edge.kind, node, after)
            following[id(edge.parent)] = node

    def _mappings_dropped(self, files: set[str]) -> dict[int, Node]:
        """Drop each context mapping read from files, which a read of them now makes again; the nodes that held them."""
        mappings = [node for node in self._in_graph.nodes("ContextMapping") if _posix(node.source.file) in files]
        holders = {id(parent): parent for node in mappings if (parent := self._edges.direct_parent(node)) is not None}
        self._dropped(mappings)
        return holders

    def _dropped(self, nodes: list[Node]) -> None:
        for practice in self._reading.graph.practices.opened.values():
            practice.reading.in_graph.edge_index.drop_touching(nodes)
        self._in_graph.drop(nodes)

    def _sections_matched(self, document: _DomainDocument, cards: set[str]) -> None:
        """Have the graph hold one node for each section document now writes: each it holds from document that is no
        longer written dropped with what is under it, and each written anew added under its parent, as an edit of the
        document's own lines takes them (*MovedInGraph*)."""
        written = _written_sections(document)
        taken = MovedInGraph(self._in_graph, document.relative)
        gone = [node for kind in (*_SECTION_TYPES, *BLOCK_KINDS) for node in self._in_graph.nodes(kind) if _posix(node.source.file) == document.relative and node.path not in written and (kind != "DomainEvent" or node.has_fact(DESCRIBED_FACT))]
        for path in [node.path for node in gone]:
            taken.removed(path)
        parts = DomainModelAsRead(self._reading, document.relative)
        for path, (line, kind) in written.items():
            held = [node for node in self._in_graph.nodes_at_path(path) if node.type in (*_SECTION_TYPES, *BLOCK_KINDS)]
            above = path.rpartition("/")[0]
            parent = next((node for node in self._in_graph.nodes_at_path(above) if node.type in _SECTION_TYPES), None) if above else self._in_graph.root
            if parent is not None and parent.type == "Aggregate" and not _is_written_in(parent, document.relative) and not self._is_of_this_alone(parent, held, kind, document):
                continue
            if not held and parent is not None:
                taken.added_from(parts, line, parent)
            elif held and kind is not None and (held[0].type != kind or path in cards):
                self._made_kind(held[0], kind, line, document)

    def _is_of_this_alone(self, aggregate: Node, held: list[Node], kind: str | None, document: _DomainDocument) -> bool:
        """Whether a card of document under aggregate, which another document describes first, is a building block of
        this document alone (``_read_blocks_of_this_alone``): the one in held, or, when that holds none, one of kind to
        add."""
        if held:
            return _is_written_in(held[0], document.relative)
        return kind != "EntityRoot" or not self._edges.from_parent("root", aggregate)

    def _made_kind(self, block: Node, kind: str, line: int, document: _DomainDocument) -> None:
        """Have block, a building block whose card now names kind or declares other members, be the kind it names and
        hold what the card, on line, now says: its own facts when it is read from the card, and each member the card
        declares. The block and each member the card still declares stay the nodes they were, so every link to them is
        kept."""
        if block.type != kind:
            self._blocks.retyped(block, kind)
        described, card = next(((aggregate, each) for aggregate in document.map.every_aggregate for each in aggregate.classes if each.line == line), (None, None))
        if card is None:
            return
        document.written.place(card)
        if _posix(block.source.file) == document.relative:
            self._card_facts_taken(block, kind, card)
        self._members_matched(document, block, card, document.names.of_card(described, card.name))

    def _card_facts_taken(self, block: Node, kind: str, card: OoadClass) -> None:
        """Have block hold the facts card, the card it is read from, now gives it."""
        read = self._blocks.block_of(TacticalClass(card), kind)
        if isinstance(block, BuildingBlock):
            block.tactical = read.tactical
        else:
            _facts_taken(block, read.facts)
        block.name = card.name

    def _members_matched(self, document: _DomainDocument, block: Node, card: OoadClass, owner: str) -> None:
        """Have block hold one node for each member card declares, in the card's order: one it declares still keeps its
        node and takes its facts, one it declares no longer is dropped, and one written anew is added."""
        index = self._in_graph.edge_index
        written = {_member_key(each): each for each in [*(prop for prop in card.properties if not isinstance(prop, DomainEvent)), *card.operations]}
        held = {_member_key(each): each for each in index.direct_children(block) if each.type in _MEMBER_KINDS and _posix(each.source.file) == document.relative}
        self._dropped([each for name, each in held.items() if name not in written])
        self._dropped([each for each in index.direct_children(block) if each.type == "Concept" and _posix(each.source.file) == document.relative])
        self._dropped(self._summary_nodes(block, document.relative))
        for name, member in written.items():
            if name in held:
                member.keep_owner()
                if isinstance(member, Operation):
                    member.source_facts.load()
                _facts_taken(held[name], {fact: getattr(member, fact) for fact in member.graph_facts if hasattr(member, fact)})
                _placed_at(held[name], document.relative, (member.line or card.line, member.line or card.line))
        self._read_members(document, block, card, owner, set(held) & set(written))
        following = None
        members = {_member_key(each): each for each in index.direct_children(block) if each.type in _MEMBER_KINDS}
        for name in reversed(written):
            if following is not None and name in members:
                index.move_before("owns", members[name], following)
            following = members.get(name, following)
        for concept in card.concepts:
            for member in (members[_member_key(each)] for each in concept.members if _member_key(each) in members):
                self._edges.relate("groups", concept, member)

    def _hold_sections(self, document: _DomainDocument) -> None:
        """Hold the node of each context, aggregate and building block document writes, at its lines there, and the
        members its cards type, with the edges a read of the cards gives them taken off."""
        placed: set[int] = set()
        for described in document.map.every_context:
            node = self._held_at(heading_path(described), "BoundedContext")
            if node is not None:
                self._context_nodes[id(described)] = node
            if node is not None and id(node) not in placed and _is_written_in(node, document.relative):
                placed.add(id(node))
                _placed_at(node, document.relative, document.written.of_context(described))
                above = self._context_nodes.get(id(described.parent))
                if above is not None and not self._edges.from_parent("belongsTo", node):
                    self._edges.relate("belongsTo", node, above)
        for described in document.map.every_aggregate:
            key, node = self._keys.hold(document, described, heading_path(described)), self._held_at(heading_path(described), "Aggregate")
            if node is None:
                continue
            self._aggregates.setdefault(key, node)
            if not _is_written_in(node, document.relative):
                elsewhere = [(card, block) for card, block in self._cards_with_blocks(node, described) if block is not None and not _is_written_in(block, document.relative)]
                self._described_first_elsewhere.setdefault(document.relative, []).extend(block for _card, block in elsewhere)
                self._hold_blocks(document, node, described, key, {id(card) for card, _block in elsewhere})
                continue
            _placed_at(node, document.relative, document.written.of_aggregate(described))
            self._hold_blocks(document, node, described, key)

    def _hold_blocks(self, document: _DomainDocument, aggregate: Node, described: Aggregate, key: tuple[str, ...], but_for: set[int] = frozenset()) -> None:
        """Hold the node of each building block described draws, and what its members' types name, but for the cards
        but_for holds, by their model object, which another document describes first."""
        index = self._in_graph.edge_index
        held = {child.local_name: child for child in index.direct_children(aggregate) if child.type in BLOCK_KINDS}
        for card in described.classes:
            block = held.get(Name(card.name).kebab)
            if block is None or id(card) in but_for:
                continue
            document.written.place(card)
            _placed_at(block, document.relative, (card.line, card.end_line or card.line))
            members = {_member_key(child): child for child in index.direct_children(block) if child.type in _MEMBER_KINDS}
            for written in (each for each in (*card.properties, *card.operations) if _member_key(each) in members and each.line):
                if _is_written_in(members[_member_key(written)], document.relative):
                    _placed_at(members[_member_key(written)], document.relative, (written.line, written.line))
            index.drop_edges([edge for node in (block, *members.values()) for edge in index.leaving(node) if edge.kind in _CARD_RELATIONS and edge.child.practice is block.practice])
            self._described.setdefault(document.relative, []).append((block, card))
            if block.type == "EntityRoot":
                self._roots[key] = block
            typed = self._typed.setdefault(document.relative, [])
            for prop in (each for each in card.properties if _member_key(each) in members):
                typed.append((members[_member_key(prop)], "hasType", getattr(prop, "type_hint", "") or ""))
            for operation in (each for each in card.operations if _member_key(each) in members):
                held_operation = members[_member_key(operation)]
                typed.append((held_operation, "returnType", operation.return_type or ""))
                typed.extend((held_operation, "invokes", _callee_receiver(callee.strip())) for callee in operation.callees)

    def aggregate_added(self, document: _DomainDocument, described: Aggregate, context: Node) -> Node:
        """The aggregate described, just put in document under context's heading, read under context as a read of the
        whole document reads it (``_read_aggregate``)."""
        self._context_nodes[id(described.parent)] = context
        self._keys.hold(document, described, heading_path(described))
        return self._read_aggregate(document, described)

    def _context_of(self, document: _DomainDocument, described: Aggregate) -> Node:
        """The bounded context an aggregate no context's file links sits under: the one whose heading the aggregate's
        section sits under in its document, unless that context's file links its aggregates, which then leaves this one
        out; else the one around the aggregate's own folder, when the folder at its heading's path is there; else the one
        around the folder the document describes, else the root."""
        heading = self._context_nodes.get(id(described.parent))
        under = heading if heading is not None and not self._links.written_by(heading) else None
        return under or self._context_of_folder(described) or self._contexts.around(folder_of(folder_of(document.relative))) or self._in_graph.root

    def _context_of_folder(self, described: Aggregate) -> Node | None:
        """The bounded context around the folder at the path described's heading stands at, when the working copy holds
        that folder: where its code is read from, so the aggregate stands at the path a read of that code gives it,
        whether or not the code is read yet, as a graph opened by names has not read it."""
        folder = "/".join(heading_path(described))
        return self._contexts.around(folder) if (self._reading.root / folder).is_dir() else None

    def _owner_kept(self, described: BoundedContext, aggregate: Node) -> None:
        """Keep the owner described, the context a document heads the aggregate under (`## Ordering | custom`), names on
        the context whose folder holds the aggregate, when that folder's own card names none (`# Ordering`): a drawing
        of the document spells the cells' ids of the context and its aggregates with it, so a context without it is
        drawn under ids no drawing holds. A context a saved graph made holds its owner among its facts."""
        context = self._contexts.around(aggregate.source.file)
        if context is None or not described.owner or context.get_fact("owner"):
            return
        if "owner" in context.graph_facts:
            context.owner = described.owner
        else:
            context.set_fact("owner", described.owner)

    def _read_aggregate(self, document: _DomainDocument, described: Aggregate) -> Node:
        """The aggregate at the document's section for it: the aggregate the folder of that name under the folder the
        document describes holds, which takes the section's place, else one added at the section, under the bounded
        context whose own file links that section, else under the context its heading names. It holds a building block
        for each class the document draws in it."""
        start, end = document.written.of_aggregate(described)
        linked = self._links.opening(document, start)
        node = self._held_aggregate(document, described)
        if node is not None:
            node.written_at(Location(document.relative, start, end))
            node.name = described.name
            self._owner_kept(described.parent, node)
        else:
            context = linked[0] if linked is not None else self._context_of(document, described)
            aggregate = Aggregate(described.name, 1)
            node = self._in_graph.add(aggregate, f"ddd:Aggregate:{document.relative}:{document.names.of_aggregate(described)}", Location(document.relative, start, end))
            self._edges.link("owns", context, node)
            self._edges.relate("belongsTo", node, context)
        self._description_given(node, described)
        self._read_blocks(document, node, described)
        return node

    def _description_given(self, node: Node, described: Aggregate) -> None:
        """Give node what the document's section says the aggregate keeps true, its paragraphs as one line: on the
        aggregate it is, or among the facts of an aggregate a saved graph kept as a plain node."""
        description = " ".join(described.description.split())
        if "description" in node.graph_facts:
            node.description = description
        else:
            node.set_fact("description", description)

    def _held_aggregate(self, document: _DomainDocument, described: Aggregate) -> Node | None:
        """The aggregate a folder of the code holds at the path the document's section stands at: the folder named for
        the aggregate, in the kebab case of its name, inside the module its context names, else inside the folder the
        document describes; none when no such folder holds an aggregate."""
        held = self._held_at(heading_path(described), "Aggregate")
        if held is not None and (self._reading.root / held.source.file).is_dir():
            return held
        under = PurePosixPath(_module_folder(document, described.parent) or folder_of(folder_of(document.relative)))
        name = Name(described.name).kebab
        for node in self._in_graph.nodes("Aggregate"):
            folder = PurePosixPath(node.source.file)
            if folder.parent == under and Name(folder.name).kebab == name and (self._reading.root / node.source.file).is_dir():
                return node
        return None

    def _held_at(self, path: tuple[str, ...], node_type: str) -> Node | None:
        """The node of node_type the graph already holds at path, which a folder of the code made: the one node a
        heading of the same path is too."""
        return next((node for node in self._in_graph.nodes_at_path("/".join(path)) if node.type == node_type), None)

    def _read_blocks(self, document: _DomainDocument, aggregate: Node, described: Aggregate) -> None:
        """A building block under aggregate for each class the document's section draws in it that is one, at the card
        that draws it: the block the code declares, else one added at the card, with its members."""
        for oclass in described.classes:
            self.block_added(document, aggregate, described, oclass)

    def block_added(self, document: _DomainDocument, aggregate: Node, described: Aggregate, oclass: OoadClass) -> None:
        """The building block oclass, a class the document's section for described draws, is, under aggregate at the
        card that draws it: the block the code declares, else one added at the card, with its members; nothing for a
        class that is no building block."""
        tactical = TacticalClass(oclass)
        kind = tactical.inferred_kind([each.name for each in described.classes])
        if kind is None:
            return
        document.written.place(oclass)
        start = aggregate.source.start_line
        location = Location(document.relative, oclass.line or start, oclass.end_line or start)
        block = self._declared_block(aggregate, oclass)
        if block is not None:
            block.written_at(location)
        else:
            block = self._blocks.add(aggregate, self._blocks.block_of(tactical, kind), location, document.names.of_card(described, oclass.name))
            block.set_fact(DESCRIBED_FACT, True)
        self._read_members(document, block, oclass, document.names.of_card(described, oclass.name))
        self._described.setdefault(document.relative, []).append((block, oclass))
        if kind == "EntityRoot":
            self._roots[self._keys.of(described)] = block

    def _declared_block(self, aggregate: Node, card: OoadClass) -> Node | None:
        """The building block the code declares in aggregate that card, the document's card, describes: the one at the
        card's path under the aggregate, its class named as the card names it; none when the code declares no class of
        that name in the aggregate, so a class renamed in one format alone is a removal and an addition."""
        name = Name(card.name).kebab
        found = (edge.child for kind in ("root", "owns") for edge in self._edges.from_parent(kind, aggregate))
        return next((block for block in found if block.type in BLOCK_KINDS and Name(block.name).kebab == name and not block.has_fact(DESCRIBED_FACT)), None)

    def _read_members(self, document: _DomainDocument, block: Node, oclass: OoadClass, owner: str, held: set[tuple[str, str]] = frozenset()) -> None:
        """Each property the card declares, then each domain operation, under its block at the line that declares it, so
        a view that shows the class's card, such as the story explorer's class box, reads its members from the graph, and
        a scenario's realization that names an operation links its step to it, as a story test's step links to the code
        it calls. An event the event map puts on the root's card is read by ``_read_events``, under the aggregate that
        emits it, not as a property. Each member's id names its card owner. The members block holds already, named in held, are left as they are.
        The responsibilities and rules its summary states come first, as the card writes them above its members."""
        self._read_summary(document, block, oclass, owner)
        for prop in (item for item in oclass.properties if not isinstance(item, DomainEvent) and _member_key(item) not in held):
            prop.keep_owner()
            line = prop.line or block.source.start_line
            node = self._in_graph.add(prop, f"ddd:Property:{document.relative}:{prop.name}:{owner}", Location(document.relative, line, line))
            node.read_at(MODEL_FIDELITY)
            self._edges.link("owns", block, node)
            self._typed.setdefault(document.relative, []).append((node, "hasType", getattr(prop, "type_hint", "") or ""))
        self._read_operations(document, block, oclass, owner, held)
        self._read_concepts(document, block, oclass, owner)

    def _read_summary(self, document: _DomainDocument, block: Node, oclass: OoadClass, owner: str) -> None:
        """Each responsibility the card's summary names, under its block, holding the business rules written under its
        bullet, and each rule of the whole class, under the block itself (*ClassSummary*), all at the card's line, so a
        rule is found by the path of what it governs."""
        summary = ClassSummary(oclass.intent)
        line = oclass.line or block.source.start_line
        at = Location(document.relative, line, line)
        for bullet in summary.bullets:
            node = self._in_graph.add(Responsibility(bullet.name), f"ddd:Responsibility:{document.relative}:{bullet.name}:{owner}", at)
            self._edges.link("responsibilities", block, node)
            for rule in bullet.rules:
                self._edges.link("rules", node, self._in_graph.add(Invariant(rule), f"ddd:Invariant:{document.relative}:{bullet.name}:{rule}:{owner}", at))
        # A card written before summaries stated their rules lists those of the whole class under **Invariants**.
        for rule in dict.fromkeys([*summary.class_rules, *oclass.invariants]):
            self._edges.link("rules", block, self._in_graph.add(Invariant(rule), f"ddd:Invariant:{document.relative}:{rule}:{owner}", at))

    def _summary_nodes(self, block: Node, relative: str) -> list[Node]:
        """The responsibilities and rules block holds from its card in the document at relative, with the rules under
        each responsibility."""
        index = self._in_graph.edge_index
        held = [each for each in index.direct_children(block) if each.type in ("Responsibility", "Invariant") and _posix(each.source.file) == relative]
        return [*held, *(rule for each in held if each.type == "Responsibility" for rule in index.direct_children(each))]

    def _read_concepts(self, document: _DomainDocument, block: Node, oclass: OoadClass, owner: str) -> None:
        """Each concept the card gathers its members by, under its block at the line of its heading, grouping the
        members that serve it, so the class box shows one section for each."""
        for concept in oclass.concepts:
            line = concept.line or block.source.start_line
            node = self._in_graph.add(concept, f"ddd:Concept:{document.relative}:{concept.name}:{owner}", Location(document.relative, line, line))
            self._edges.link("concepts", block, node)
            concept.members.record_all()

    def _read_operations(self, document: _DomainDocument, block: Node, oclass: OoadClass, owner: str, held: set[tuple[str, str]]) -> None:
        for operation in (item for item in oclass.operations if _member_key(item) not in held):
            operation.keep_owner()
            operation.source_facts.load()
            line = operation.line or block.source.start_line
            node = self._in_graph.add(operation, f"ddd:Operation:{document.relative}:{operation.name}:{owner}", Location(document.relative, line, line))
            node.read_at(MODEL_FIDELITY)
            self._edges.link("owns", block, node)
            self._typed.setdefault(document.relative, []).append((node, "returnType", operation.return_type or ""))
            for callee in operation.callees:
                self._typed[document.relative].append((node, "invokes", _callee_receiver(callee.strip())))

    def _relate_blocks(self) -> None:
        """Within each document, each member a card types to the blocks its type names (a property ``hasType``, an
        operation ``returnType``), each operation to the block each call it writes is made on (``invokes``), and each block to every other block its card relates it to (``dependsOn``): the
        classes its properties' types and its operations' return types name, the classes its operations call, and the
        classes it extends. A type names a class by a link to the class's heading, or by the name of a class its own
        document describes, as code names a class its own file declares; never a class of that name in another
        document."""
        for relative, described in self._described.items():
            named = [*(block for block, _card in described), *self._described_first_elsewhere.get(relative, [])]
            classes = _DocumentClasses(self._reading.domain_documents.of(relative), relative, named)
            for node, kind, written in self._typed.get(relative, []):
                for other in classes.named_in(written, node):
                    self._edges.relate(kind, node, other)
            self._relate_dependencies(classes, described)

    def _relate_dependencies(self, classes: "_DocumentClasses", described: list[tuple[Node, OoadClass]]) -> None:
        """Each described block to every other block of its document its card relates it to (``dependsOn``)."""
        for block, card in described:
            for other in (other for other in classes.named_in(_card_relations(card), block) if other is not block):
                self._edges.relate("dependsOn", block, other)
            self._relate_links(classes, block, card)

    def _relate_links(self, classes: "_DocumentClasses", block: Node, card: OoadClass) -> None:
        """What block is linked to by its members' types, as its kind is linked (*BlockLinks*): an entity to the entities
        it associates with, a factory to the root it creates, a specification to what it judges, and a domain service
        to the aggregate of each root it takes. A repository's link is made of its operations (``_link_kept_root``)."""
        links = next((each for each in self._reading.links_written_by(block, block.type).values() if isinstance(each, BlockLinks)), None)
        if links is None or block.type == "Repository":
            return
        for named in classes.named_in(links.named_on(card), block):
            target = self._edges.direct_parent(named) if links.relation == "worksOn" and named.type == "EntityRoot" else named
            if target is not None and target is not block and block.schema.leads(block.type, links.relation, target):
                self._edges.relate(links.relation, block, target)

    def _read_integrations(self, document: _DomainDocument) -> None:
        """Each integration the document writes under an aggregate, as a context mapping from that aggregate to the
        aggregate it reaches, once for the two; and the root of the first associates with the root of the second."""
        for described in document.map.every_aggregate:
            for integration in described.integrations:
                self._read_mapping(document, described, integration)

    def _read_mapping(self, document: _DomainDocument, described: Aggregate, integration: Integration) -> None:
        """The context mapping integration writes under described, from it to the aggregate it reaches; none when it
        reaches no aggregate the documents describe, or described itself."""
        target = document.map.aggregate_reached_by(integration)
        local, remote = self._keys.of(described), self._keys.of(target) if target is not None else None
        if remote not in self._aggregates or remote == local:
            return
        mapping = ContextMapping(f"{described.parent.name} · {described.name}", f"{target.parent.name} · {target.name}")
        for field in Integration.FIELDS:
            setattr(mapping, field, getattr(integration, field))
        entry = f"- {integration.target}"
        line = document.line_of(entry, document.written.of_aggregate(described))
        if any(self._reaches(node, local, remote) for node in self._in_graph.nodes("ContextMapping")):
            return
        node = self._in_graph.add(mapping, f"ddd:ContextMapping:{document.relative}:{line}", Location(document.relative, line, line))
        self._edges.link("mappedTo", self._edges.direct_parent(self._aggregates[local]) or self._in_graph.root, node)
        self._edges.relate("local", node, self._aggregates[local])
        self._edges.relate("remote", node, self._aggregates[remote])
        if local in self._roots and remote in self._roots:
            self._edges.relate("associates", self._roots[local], self._roots[remote])

    def _reaches(self, mapping: Node, local: tuple[str, ...], remote: tuple[str, ...]) -> bool:
        """Whether a mapping already held joins the two described aggregates."""
        sides = [[edge.child for edge in self._edges.from_parent(side, mapping)] for side in ("local", "remote")]
        return sides == [[self._aggregates[local]], [self._aggregates[remote]]]

    def _read_events(self, document: _DomainDocument) -> None:
        """Each event the document's aggregates emit, once, under the aggregate that emits it, with that aggregate as
        its producer and each aggregate whose heading its event map links as a consumer."""
        for described in document.map.every_aggregate:
            producer = self._aggregates[self._keys.of(described)]
            for event in described.events:
                self._read_event(document, producer, event)

    def _read_event(self, document: _DomainDocument, producer: Node, event: DomainEvent) -> None:
        """The event the event map lists, under the aggregate that emits it: the node of the card that aggregate draws
        for it, which holds its payload, else one at the map's line for it."""
        line = document.map.event_map.line_of(event.name) or 1
        node = next((child for child in self._edges.direct_children(producer) if child.type == "DomainEvent" and child.name == event.name), None)
        if node is None:
            node = self._in_graph.add(DomainEvent(event.name, 1), f"ddd:DomainEvent:{document.relative}:{event.name}", Location(document.relative, line, line))
            self._edges.link("owns", producer, node)
            self._edges.relate("belongsTo", node, producer)
        elif not node.has_fact(DESCRIBED_FACT):
            _placed_at(node, document.relative, (line, line))
        self._events_read.add(id(node))
        self._edges.relate("producer", node, producer)
        for consumer in event.consumers:
            aggregate = self._aggregates.get(self._keys.of(consumer))
            if aggregate is not None:
                self._edges.relate("consumers", node, aggregate)


class DescribedSections:
    """*DescribedSections* is the map of one document as an edit changes it: every context, aggregate, card and event in
    the order the document writes them (``MarkdownBoundedContextMap.parse_as_written``), each found by the line of its
    heading, and the lines the map writes."""

    def __init__(self, relative: str, text: str) -> None:
        self._document = _DomainDocument(relative, text, MarkdownBoundedContextMap().parse_as_written(text, relative))
        self.map = self._document.map

    @property
    def file(self) -> str:
        """The document, by its path from the practice's root."""
        return _posix(self._document.relative)

    @property
    def lines(self) -> list[str]:
        """The document as the markdown format writes the map now."""
        return self.map.save().splitlines()

    def event_map_begun(self) -> None:
        """Have each event of a document with no event map hold who reacts to it, as `consumes events:` says, for the
        event map an edit begins (*EventMapSection* ``reacting_by_name``)."""
        aggregates = self.map.every_aggregate
        self.map.event_map.reacting_by_name([event for each in aggregates for event in each.events], aggregates)

    def refuse_reaction_in_words(self, event: str, path: str) -> None:
        """Refuse to take the aggregate at path out of those that react to event, when only words say that it does: a
        line of the event map, or `consumes events:` of the aggregate (*EventMapInWords*)."""
        reacting = next((each for each in self.map.every_aggregate if self.path_of(each) == path), None)
        if reacting is not None:
            self.map.event_map.refuse_reaction(event, reacting)

    @property
    def cards(self) -> dict[str, str]:
        """What each card the map draws writes, by the path its block stands at, with the events the document has its
        root publish, which a root holds among its members."""
        return {
            f"{'/'.join(heading_path(aggregate))}/{Name(card.name).kebab}": "\n".join([*self.map.card_rendered(card), *(each.name for each in card.properties if isinstance(each, DomainEvent))])
            for aggregate in self.map.every_aggregate
            for card in aggregate.classes
        }

    def context(self, line: int) -> BoundedContext:
        """The context whose heading is on line."""
        return next(each for each in self.map.contexts if self._document.written.of_context(each)[0] == line)

    def path_of(self, described: BoundedContext | Aggregate) -> str:
        """The path the heading of described stands at (``heading_path``)."""
        return "/".join(heading_path(described))

    def aggregate(self, line: int) -> Aggregate:
        """The aggregate whose heading is on line."""
        return next(each for each in self.map.every_aggregate if self._document.written.of_aggregate(each)[0] == line)

    def card(self, line: int) -> OoadClass:
        """The card whose heading is on line, under the aggregate that draws it (``holder_of``)."""
        return next(card for aggregate in self.map.every_aggregate for card in aggregate.classes if card.line == line)

    def card_at(self, path: str) -> OoadClass | None:
        """The first card whose block stands at path; none when no aggregate draws one there."""
        return next((card for each in self.map.every_aggregate for card in each.classes if f"{self.path_of(each)}/{Name(card.name).kebab}" == path), None)

    def holder_of(self, card: OoadClass) -> Aggregate:
        """The aggregate that draws card."""
        return next(each for each in self.map.every_aggregate if any(card is held for held in each.classes))

    def headed_at(self, path: str) -> BoundedContext | Aggregate:
        """The context or aggregate whose heading stands at path (``path_of``), as a read joins it to the node of
        that path."""
        return next(each for each in [*self.map.every_context, *self.map.every_aggregate] if self.path_of(each) == path)

    def renamed(self, line: int, name: str) -> None:
        """Call the context or aggregate whose heading is on line name."""
        section = next((each for each in self.map.every_aggregate if self._document.written.of_aggregate(each)[0] == line), None)
        self.map.renamed(section or self.context(line), name)


def _written_sections(document: _DomainDocument) -> dict[str, tuple[int, str | None]]:
    """The line and the node type of each context, aggregate and building block document writes, by the path it stands
    at, each before what is under it."""
    written: dict[str, tuple[int, str | None]] = {}
    for context in document.map.every_context:
        written.setdefault("/".join(heading_path(context)), (document.written.of_context(context)[0], "BoundedContext"))
    for aggregate in document.map.every_aggregate:
        path = "/".join(heading_path(aggregate))
        written.setdefault(path, (document.written.of_aggregate(aggregate)[0], "Aggregate"))
        names = [each.name for each in aggregate.classes]
        for card in aggregate.classes:
            kind = TacticalClass(card).inferred_kind(names)
            if kind is not None:
                written.setdefault(f"{path}/{Name(card.name).kebab}", (card.line, kind))
    return written


class DomainModelAsRead:
    """*DomainModelAsRead* are the *PartsAsRead* of a domain model document: the aggregate it now heads at a path, read
    from the document as it is on disk now, and that aggregate recorded under its bounded context as a read of the
    document records it (*_DescribedDomain* ``aggregate_added``)."""

    def __init__(self, reading: DddReading, relative: str) -> None:
        # The document is read from disk, so a batch of edits holding its writes writes them first.
        reading.graph.file_texts.write_held()
        self._document = _DomainDocument(relative, text_at(reading.root / relative))
        self._domain = _DescribedDomain(reading, _ContextFolders(), _LinkedAggregates())
        # The aggregate each class part_at found draws it, by the class.
        self._holders: dict[int, Aggregate] = {}

    def part_at_line(self, line: int) -> BoundedContext | Aggregate | OoadClass | None:
        """The context whose heading the document writes on line; else the aggregate whose heading the document writes on line; else the class whose card an aggregate draws
        beginning on line, as a read places a building block under its aggregate (*CardLines*)."""
        for context in self._document.map.every_context:
            if self._document.written.of_context(context)[0] == line:
                return context
        for aggregate in self._document.map.every_aggregate:
            if self._document.written.of_aggregate(aggregate)[0] == line:
                return aggregate
            card = next((each for each in aggregate.classes if each.line == line), None)
            if card is not None:
                self._holders[id(card)] = aggregate
                return card
        return None

    def recorded(self, part: BoundedContext | Aggregate | OoadClass, parent: Node) -> None:
        """Record part under parent: a context under the one it is part of or the root, an aggregate under its bounded
        context, a class as the building block it is under
        its aggregate, as a read of the document records each."""
        if id(part) in self._holders:
            self._domain.block_added(self._document, parent, self._holders[id(part)], part)
            return
        if isinstance(part, BoundedContext):
            self._domain.context_added(self._document, part, parent)
        else:
            self._domain.aggregate_added(self._document, part, parent)


class _HeadingKeys:
    """What makes headings of the documents one node of the domain: the path they stand at (``heading_path``). Headings at
    one path in different documents, such as a context the bounded-context map and the domain model both head, are one
    node; a heading at a path another heading of its own document already stands at, which a copied heading makes, is a
    node of its own, so the graph names the two siblings of one name rather than joining them."""

    def __init__(self) -> None:
        self._by_heading: dict[int, tuple[str, ...]] = {}
        # Each document with the paths its headings stand at so far.
        self._held: set[tuple[str, tuple[str, ...]]] = set()

    def hold(self, document: "_DomainDocument", described: BoundedContext | Aggregate, path: tuple[str, ...]) -> tuple[str, ...]:
        """The key of described, a heading of document standing at path, held for ``of``."""
        key = ("path", *path)
        if (document.relative, path) in self._held:
            key = (document.relative, *path, str(len(self._by_heading)))
        self._held.add((document.relative, path))
        self._by_heading[id(described)] = key
        return key

    def of(self, described: BoundedContext | Aggregate) -> tuple[str, ...] | None:
        """The key held for described; none for a heading no document heads."""
        return self._by_heading.get(id(described))


def _member_key(member: Property | Operation | Node) -> tuple[str, str]:
    """What tells member, a property or an operation as a card writes it or the graph holds it, from its class's others:
    its kind beside its name, since a class may hold a property and an operation of one name, such as `received`."""
    return ("Operation" if isinstance(member, Operation) or getattr(member, "type", "") == "Operation" else "Property", member.local_name)


def _facts_taken(node: Node, facts: dict) -> None:
    """Have node hold facts, those a read of its lines now gives it; the class a member names as its owner is kept as
    the member keeps it (``keep_owner``). A fact the member was read with is given to the member itself, and one it
    works out is kept beside it only while it works out another, so an edit put back leaves what the first read did."""
    for fact, value in facts.items():
        if fact == "owner" and hasattr(node, "_declared_by"):
            node._declared_by = value
        elif _is_given(node, fact):
            if getattr(node, fact, None) != value:
                node.keep_fact(fact, value)
        elif fact in node.graph_facts and getattr(node, fact, None) == value:
            node.forget_fact(fact)
        else:
            node.set_fact(fact, value)
    node.forget_rules()


def _is_given(node: Node, fact: str) -> bool:
    """Whether fact is one node's parsed part was given, so it takes another; not one it works out from what it holds."""
    held = getattr(type(node), fact, None)
    return fact in node.graph_facts and not (isinstance(held, property) and held.fset is None)


def _is_written_in(node: Node, file: str) -> bool:
    return any(_posix(place.file) == file for place in node.places.values())


def _placed_at(node: Node, file: str, lines: tuple[int, int]) -> None:
    """Place node at lines of file: where it is read from, or its place in a file it is written in besides."""
    if _posix(node.source.file) == file:
        node.source.start_line, node.source.end_line = lines
    else:
        node.written_at(Location(file, *lines))


def _posix(file: str | None) -> str:
    return (file or "").replace("\\", "/")


def heading_path(described: BoundedContext | Aggregate) -> tuple[str, ...]:
    """The path a context or aggregate heading stands at: the kebab case of the name of each context it sits in, then
    its own."""
    contexts = described.enclosing_contexts if isinstance(described, BoundedContext) else [*described.parent.enclosing_contexts, described]
    return tuple(Name(item.name).kebab for item in contexts)


def _module_folder(document: "_DomainDocument", context: BoundedContext) -> str | None:
    """The folder of the code the module line of a context heading names, from the practice's root, read from the
    folder the document describes; none for a context that names no module."""
    if not context.module_name:
        return None
    return posixpath.normpath(posixpath.join(folder_of(folder_of(document.relative)), context.module_name.strip("/")))


def _card_relations(card: OoadClass) -> str:
    """What a card writes that relates its class to others, as one text: its properties' types, a collection's
    included, its operations' return types, the receivers of the calls its operations write, and the classes it
    extends."""
    hints = [member.type_hint for member in card.properties if getattr(member, "type_hint", "")]
    hints += [operation.return_type for operation in card.operations if operation.return_type]
    called = [_callee_receiver(callee.strip()) for operation in card.operations for callee in operation.callees]
    return " ".join([*hints, *called, *card.bases])


def _callee_receiver(callee: str) -> str:
    """What a call a card writes is called on: its link to a class's heading, or the name before its first dot."""
    linked = _LINK.match(callee)
    return linked.group(0) if linked is not None else callee.partition(".")[0].partition("(")[0]


class _DocumentClasses:
    """The building blocks one document describes, as its cards' types name them: by a link to a block's heading in
    that document, or by the name of a block it describes: of two called by one name, the one in the aggregate of the card
    that names it, else the first the document writes."""

    def __init__(self, document: "_DomainDocument | None", relative: str, blocks: list[Node]) -> None:
        self._document = document
        self._relative = relative
        self._blocks = blocks
        self._by_name: dict[str, list[Node]] = {}
        for block in blocks:
            self._by_name.setdefault(block.name, []).append(block)

    def named_in(self, written: str, naming: Node) -> list[Node]:
        """The blocks written, the words of naming, a block or a member of one, names, each once, in the order it names
        them: each link's heading, then each name outside the links."""
        found: list[Node] = []
        for link in _LINK.finditer(written):
            found.extend(self._at_heading(link))
        for name in _TYPE_NAME.findall(_LINK.sub(" ", written)):
            if name in self._by_name:
                found.append(self._beside(naming, self._by_name[name]))
        return list(dict.fromkeys(found))

    @staticmethod
    def _beside(naming: Node, called: list[Node]) -> Node:
        """The one of called, the blocks of one name, in naming's aggregate; else the first."""
        if len(called) == 1:
            return called[0]
        parent_of = naming.practice.reading.in_graph.edge_index.direct_parent
        aggregate = parent_of(naming)
        while aggregate is not None and aggregate.type != "Aggregate":
            aggregate = parent_of(aggregate)
        return next((block for block in called if parent_of(block) is aggregate), called[0])

    def _at_heading(self, link: re.Match) -> list[Node]:
        """The block whose card sits at the heading a link to this document names; none for a link elsewhere."""
        if self._document is None or not link.group("anchor") or (link.group("path") and posixpath.basename(link.group("path")) != posixpath.basename(self._relative)):
            return []
        line = self._document.line_anchored(link.group("anchor"))
        return [block for block in self._blocks if line is not None and any((place.file, place.line) == (self._relative, line) for place in block.places.values())]
