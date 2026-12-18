"""DDD's map — the bounded contexts and aggregates (schema ``is: module``), and the arcs between aggregates.

BoundedContext and Aggregate subclass Module; the building blocks an aggregate holds are in ``building_blocks``. Every
format reads into these nodes and writes from them: an aggregate holds its building blocks as the cards they are, and
answers which is its root and its repository, whichever format it was read from. Graph rule slugs inherit from CE via
``harness.graph.schema_rules`` (same ``is:`` mapping as schema.yaml).
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any, Callable, NamedTuple

from harness.agent_tools import agent_tool, agent_toolset
from harness.graph.edit_write import EditWrite
from harness.graph.field_text import FieldText
from harness.graph.file_lines import text_at
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_add import NodeAdd, NodeAddRefused
from harness.graph.node_links import LINK_EDITS, LinkEdit, LinkNotWritable, LinkText
from harness.graph.location import Location
from harness.graph.node_move import NodeMove
from harness.graph.persistent_node import PersistentNode, persisted
from harness.mcp.mcp_annotations import mcp
from harness.graph.model_node import ModelChildren
from harness.graph.node_lines import NodeLines
from harness.graph.node_names import NodeNames
from harness.graph.same_places import SamePlaces
from harness.graph.graph import Graph
from harness.annotations.annotation import hosted_only
from harness.annotations.name import Name
from harness.markdown.markdown import heading_anchor

from cdd_guidance.practices.clean_engineering.model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model import joined_module_path, module_path_in
from cdd_guidance.practices.clean_engineering.model import Operation
from cdd_guidance.practices.clean_engineering.model import Relationship
from cdd_guidance.practices.clean_engineering.model import Property
from harness.graph.persistent_node import OwnLinesNotWritten
from cdd_guidance.practices.clean_engineering.model import pascal_type_names
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared
from cdd_guidance.practices.ddd.model.aggregate_folder_move import AggregateCode, AggregateFolderMove, CodeOfSection
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts, AggregateRuleBroken
from cdd_guidance.practices.ddd.model.block_in_code import DECLARED_BESIDE_THE_AGGREGATE, BlockInCode
from cdd_guidance.practices.ddd.model.block_links import BlockLinks, LinkChange, variable_of
from cdd_guidance.practices.ddd.model.event_edits import refused_when_twice
from cdd_guidance.practices.ddd.model.event_list import EventList
from cdd_guidance.practices.ddd.model.event_name import EventName
from cdd_guidance.practices.ddd.model.building_blocks import (
    DomainClass,
    DomainEvent,
    DomainNode,
    DomainService,
    Entity,
    called_class,
    plain_name,
)
from harness.graph.files_of_edit import FilesOfEdit
from cdd_guidance.practices.ddd.model.stereotypes import BUILDING_BLOCK_KINDS, STEREOTYPES_OF_KIND, TacticalClass, root_marks
from cdd_guidance.practices.ddd.model.unmarked_class import UnmarkedClass
from harness.guidance.practice_formats import FormatAdapter
from harness.installation.data_class import language_adapter

if TYPE_CHECKING:
    from cdd_guidance.practices.ddd.reading.graph_reading import DescribedSections

# The file a folder that is a bounded context names it in.
_OWN_FILE = ".context/bounded-context.md"
# The `# Title` line of a bounded context's `.context/bounded-context.md`: the context's name.
_CONTEXT_TITLE = re.compile(r"^\s*#\s+(.+?)\s*$", re.M)
# A `Local → Remote` line of a bounded context's file: a context mapping, each side naming an aggregate.
_CONTEXT_ARROW = re.compile(r"^[\s\-*>]*(.+?)\s*→\s*(.+?)\s*$")
# An aggregate a bounded context's file names as a link to its heading in the domain model: a list entry that is one
# link, `- [Cart](../../.context/domain-model.md#cart)`.
_AGGREGATE_LINK = re.compile(r"^\s*[-*]\s*\[([^\]]+)\]\(([^)\s#]+)#([^)\s]+)\)\s*$")
# The line a bounded context's file writes above the aggregates it names.
_AGGREGATES_LABEL = "Aggregates:"
# `Context · Aggregate · Entity`: the parts of a target as DDD's notations write it, the outermost first.
TARGET_SEGMENT = re.compile(r"[·•]")

# A module's path: the labels of the contexts that hold it, then its own name, as Clean Engineering nests modules.
_PATH = "/"
# The context classes with no place gather in.
_DEFAULT_CONTEXT = "Domain"
# The building blocks the tactics fidelity designs, which the aggregate view, the model fidelity's drawing, leaves out
# unless code already declares them (aggregate-view-only): a factory and a specification.
_DESIGNED_AT_TACTICS = ("Factory", "Specification")
# How an arc's target line starts across contexts, and how it names the identity it holds its target by.
_ARROWS = ("→", "->")
_HELD_BY = "(by"
# The words an arc's `key: value` lines use for its fields; `integrate:` is the sketch's word for the integration field.
_FIELD_NAMES = {"integrate": "integration", "context": "context", "aggregate": "aggregate", "entity": "entity"}
# A target written as a link to the heading of the aggregate it reaches: `[Context · Aggregate · Entity](#aggregate)`.
_TARGET_LINK = re.compile(r"^\[(?P<words>[^\]]+)\]\((?P<link>[^)\s]*#[^)\s]+)\)")


def looks_like_operation(line: str) -> bool:
    """A single lower-case word under the root names one of its operations; anything else names a member."""
    if not line or " " in line or line.endswith(":"):
        return False
    return line[0].islower()


def _drawn_name(line: str) -> str:
    """A member's name as a drawing lists it: without what its line says after ` - `."""
    return line.split(" - ", 1)[0].strip().lower()



def aggregate_cell_id(place: str) -> str:
    """The id a drawing gives the container drawn round the cards of the aggregate at place, its module's name, such
    as `Ordering | custom · Order`."""
    return f"aggregate-{Name(place).title_slug}"

class Integration:
    """An arrow from an aggregate to another class: the context, aggregate, and entity it reaches, the identity it holds
    that class by, and its fields. A target that names one class names only its entity. Every text format writes an
    arc the same way, a `- target` line, then a `key: value` line for each field, so the arc reads and writes those
    lines itself."""

    FIELDS = ("pattern", "direction", "crosses", "integration", "sync")
    """The fields of an arc, in the order its lines write them under its target."""
    PARTS = ("context", "aggregate", "entity", "held_by", "link")
    """The parts of the arc's target, each kept as its own detail when a class model keeps the arc as a dependency."""

    def __init__(self) -> None:
        # The link to the heading of the aggregate the arc reaches, `#cart`: the only way a written arc says which
        # aggregate it reaches; empty when its target is written in plain words.
        self.link = ""
        # The aggregate the arc reaches, as a drawing's arrow points at it or a document's link opens its heading; none
        # for an arc read from words.
        self.reached: Aggregate | None = None
        self.context = ""
        self.aggregate = ""
        self.entity = ""
        self.held_by = ""
        self.direction = ""
        self.crosses = ""
        self.integration = ""
        self.pattern = ""
        # Who owns what crosses, what makes it cross, and how stale it may be, as a domain model writes it.
        self.sync = ""

    @classmethod
    def from_aggregate(cls, target: "Aggregate") -> "Integration":
        """An arc to target, named by its context and its own name, and linked to target's heading."""
        integration = cls()
        integration.context, integration.aggregate = target.parent.name, target.name
        integration.link, integration.reached = f"#{target.anchor}", target
        return integration

    def retargeted(self, target: "Aggregate") -> None:
        """Reach target in place of the aggregate it reached, its fields kept, and the identity it held that by let
        go."""
        self.context, self.aggregate, self.entity, self.held_by = target.parent.name, target.name, "", ""
        self.link, self.reached = f"#{target.anchor}", target

    def target_renamed(self, old: str, target: "Aggregate") -> None:
        """Open the heading of target, the aggregate the arc reaches, which was called old, under its name now; a class
        the arc names keeps its own name."""
        self.link, self.reached = f"#{target.anchor}", target
        if self.aggregate == old:
            self.aggregate = target.name

    def context_renamed(self, old: str, new: str) -> None:
        """Name the context of the aggregate the arc reaches, which was called old, new."""
        if self.context == old:
            self.context = new

    @classmethod
    def read_arcs(cls, lines: list[str]) -> list["Integration"]:
        """The arcs the lines write: each `- target` line opens one, and the `key: value` lines under it fill it."""
        arcs: list[Integration] = []
        for line in (raw.strip() for raw in lines):
            if line.startswith("- "):
                arcs.append(cls.targeting(line[2:]))
            elif arcs and ":" in line:
                arcs[-1].read_field(line)
        return arcs

    @classmethod
    def targeting(cls, text: str) -> "Integration":
        """An arc to the target text names: `→ [Context · Aggregate · Entity](#aggregate) (by Identity)`, the link
        opening the heading of the aggregate it reaches, or the same words unlinked, or one class alone."""
        integration = cls()
        named, _, held_by = text.partition(_HELD_BY)
        named = plain_name(named)
        for arrow in _ARROWS:
            named = named.removeprefix(arrow).strip()
        linked = _TARGET_LINK.match(named)
        if linked is not None:
            named, integration.link = linked.group("words"), linked.group("link")
        parts = [part.strip() for part in TARGET_SEGMENT.split(named) if part.strip()]
        if len(parts) == 1:
            parts = ["", "", parts[0]]
        integration.context, integration.aggregate, integration.entity = (parts + ["", "", ""])[:3]
        integration.held_by = held_by.rstrip(")").strip()
        return integration

    @classmethod
    def kept_by(cls, dependency: Relationship) -> "Integration | None":
        """The arc a class model's dependency keeps, when its details name a part of the arc's target: its pattern is
        the label, the rest details."""
        if not any(dependency.details.get(key) for key in cls.PARTS):
            return None
        integration = cls()
        integration.pattern = dependency.label
        for key in (*cls.PARTS, *cls.FIELDS[1:]):
            setattr(integration, key, dependency.details.get(key, ""))
        return integration

    @property
    def target(self) -> str:
        """The target as the arc's line writes it: `→ Context · Aggregate · Entity` across contexts, the class alone
        when it names one, then the identity it is held by."""
        named = " · ".join(part for part in (self.context, self.aggregate, self.entity) if part)
        named = f"[{named}]({self.link})" if self.link else named
        written = f"{_ARROWS[0]} {named}" if self.context or self.aggregate else named
        return f"{written} {_HELD_BY} {self.held_by})" if self.held_by else written

    def lines(self) -> list[str]:
        """The arc as an aggregate writes it under `Integrations:`: `- target`, then each field it has, indented."""
        return [f"- {self.target}"] + [f"  {key}: {getattr(self, key)}" for key in self.FIELDS if getattr(self, key)]

    def read_field(self, line: str) -> None:
        """One `key: value` line under the arc's target, for a field the arc has."""
        key, value = (part.strip() for part in line.split(":", 1))
        field = _FIELD_NAMES.get(key.lower()) or (key.lower() if key.lower() in self.FIELDS else "")
        if field:
            setattr(self, field, value)

    @property
    def target_name(self) -> str:
        """The class the arrow points at: the entity when the target names one, else the aggregate."""
        return self.entity or self.aggregate

    def as_dependency(self) -> Relationship:
        """The arc as a class model keeps it on the aggregate's root: a dependency on the class it reaches, labelled by
        its pattern, with each part of its target and each of its other fields as a detail."""
        details = {key: getattr(self, key) for key in (*self.PARTS, *self.FIELDS[1:]) if getattr(self, key)}
        return Relationship(target=self.target_name, kind="dependency", label=self.pattern, details=details)


def _refuse_owner_in_name(edit: str, name: str) -> None:
    """Refuse name, a context's or an aggregate's, when it holds `|`: its heading writes the owner after one, so a read
    would give it another name (*AggregateRuleBroken*)."""
    if "|" in name:
        raise AggregateRuleBroken(edit, f"{name!r} holds `|`, which parts a context's name from its owner in a heading; give the owner as owner, and the name alone as name")


@hosted_only
class SectionNode(DomainNode):
    """A bounded context or an aggregate: a node a DDD document writes as a section, its heading and every line under
    it, which an edit writes by rendering that one section through the document's adapter before and after the edit
    and writing only the lines it changed (``PersistentNode._span_rendered``), so a person's own words stay."""

    # The line its heading was read on; none for one read from no document's lines.
    heading_line = 0
    # Its heading's anchor, numbered, when another heading before it in the document has its words: `basket-1`.
    numbered_anchor = ""
    # A section holds aggregates and building blocks, which their own tools add: a module card is not one of them.
    new_module = None
    new_class = new_package = None

    @property
    def anchor(self) -> str:
        """The anchor a link in the same document opens its heading by."""
        return self.numbered_anchor or heading_anchor(self.heading_words)

    @property
    def heading_words(self) -> str:
        """What its heading says, as a link to it names it."""
        return self.name

    @classmethod
    def kind_written_by(cls, adapter: Any) -> type:
        """This class, in every format: a DDD document and drawing write each context and aggregate as its section,
        never as the module card a Clean Engineering model writes."""
        return cls

    @classmethod
    def from_graph_node(cls, node: Any, practice: Any, file: str = "") -> SectionNode:
        """This class standing on node, a context or an aggregate of the knowledge graph, named by file, by default the
        file it was read from; it is this class in every format (``kind_written_by``), so no format is asked. A context
        or an aggregate read from its folder, which no format writes, is named by the document that describes it, the
        file its edits go through (``DddReading.document_place``)."""
        named = file or node.source.file
        place = practice.reading.document_place(node) if not Path(named).suffix else None
        loaded = cls.named(node.name).standing_on(node)
        loaded._loaded_from = named if place is None else place.file
        return loaded

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a section: what it keeps true, its description, is written by rendering its section
        through each format's adapter; any other edit as every node's (``PersistentNode.writes_edit_in``), not as the
        card of a Clean Engineering module; an edit of the whole document is written there (``document_edited``)."""
        if edit in self.document_edits:
            return DomainNode.writes_edit_in(self, format, edit)
        return self._renders_in(format, edit) if edit == "edit_description" else PersistentNode.writes_edit_in(self, format, edit)

    def moved_under(self, parent: PersistentNode, before: str = "") -> SectionNode:
        """Move this section, with everything under it, under parent, the base class's ``move_under`` tool, in the
        document that describes it (``_section_moved``), which may head a parent kept in a file of its own, such as a
        bounded context's `.context/bounded-context.md` (``move_checked``)."""
        move = self.move_checked(parent, before)
        if move.changes_nothing:
            return self
        node, reading = self._graph_node, self._graph_node.practice.reading
        others: list[str] = []

        def taken() -> None:
            # Another document that heads it heads it where it was, so what that one says stays there.
            others.extend(reading.leaving_document(self._aggregates_at_or_under(node.path), reading.document_place(node).file))
            MovedInGraph(reading.in_graph, node.source.file).made_under(node, move.parent, move.sibling)

        self.document_edited("move_under", lambda sections, line: self._section_moved(sections, line, move), taken)
        for other in others:
            reading.sections_read_again(other)
        return self

    def _aggregates_at_or_under(self, path: str) -> list[Any]:
        return [each for each in self._graph_node.practice.reading.in_graph.nodes("Aggregate") if each.path == path or each.path.startswith(f"{path}/")]

    def _section_moved(self, sections: DescribedSections, line: int, move: NodeMove) -> None:
        """Move what sections describes on line under the parent move names, just before the sibling it names."""
        raise OwnLinesNotWritten(self, "move_under")

    def removed(self) -> SectionNode:
        """Take this section and everything under it out, as any node is, once the arcs and the events of the document
        that join its aggregates to others are taken out with it (``BoundedContextMap.let_go``), so no link of another
        section opens a heading that is gone."""
        path = self._graph_node.path
        self._code_gone_first()
        place = self._graph_node.practice.reading.document_place(self._graph_node)
        if place is not None and self.change_file == place.file:
            reading = self._graph_node.practice.reading
            gone = self._aggregates_at_or_under(path)
            lines = [self._line_of(each) for each in gone if reading.document_place(each) is not None]
            with reading.sections_edited(place.file):
                self.document_edited("remove", lambda sections, line: sections.map.let_go([sections.aggregate(each) for each in lines]))
                anchors = reading.anchors_in(place.file)
                others = reading.leaving_document(gone, place.file)
                super().removed()
                reading.links_renumbered(place.file, anchors)
            reading.ids_as_read(place.file)
            for other in others:
                reading.sections_read_again(other)
            return self
        return super().removed()

    def _code_gone_first(self) -> None:
        """Refuse the removal of this section while code declares a building block in it (*AggregateRuleBroken*): a read
        of that code holds the aggregate again, so a removal from the documents alone takes nothing away."""
        declaring = CodeOfSection(self._graph_node).declaring
        if declaring:
            raise AggregateRuleBroken(f"removing {self._graph_node.path}", f"{', '.join(declaring)} still declares its classes, so it would be read from them again; take them out of the code first")

    def _line_of(self, node: Any) -> int:
        """The line of node's heading in the document that describes it."""
        return node.practice.reading.document_place(node).line

    def _aggregate_at(self, path: str) -> Any:
        """The graph's aggregate at path, a path or a link to one, described in the same document; refused when none is
        there."""
        links, named = self.links_written_by("Aggregate")["mappedTo"], LinkText(path).path
        if why := links.refused_for_type(self, "Aggregate", named):
            raise LinkNotWritable(self, "dependencies", path, why)
        return links.target_for_type(self, "Aggregate", named)

    def is_editable(self, fact: str) -> bool:
        """Its section says its name and what it keeps true; the facts of a module card are written on none."""
        return super().is_editable(fact) and fact not in Module.editable_fields

    def span_lines(self, texts: Any, place: Any) -> NodeLines:
        """Its section in its file, at place, else where it is read from: the lines its source spans, every node
        under it included."""
        return NodeLines(self._graph_node, texts, place)

    def span_read(self, lines: list[str], adapter: type) -> SectionNode | None:
        """The one context or aggregate adapter, the class of its format's adapter, reads from lines, its section; none
        for a format that writes no section (``BoundedContextMap.section_read``)."""
        return adapter().section_read(lines) if issubclass(adapter, BoundedContextMap) else None

    def span_render(self, read: SectionNode) -> list[str]:
        """read's section as the DDD document's adapter writes it, the only format that reads one."""
        return self._document_adapter().section_rendered(read)

    def span_edited(self, read: SectionNode, operation: str, arguments: dict[str, Any]) -> None:
        """Make operation's edit on read, this node as the document's adapter read it: its name, or what it keeps
        true."""
        if operation == "rename":
            read.name = arguments["name"]
        elif operation == "edit_description":
            read.description = arguments["description"].strip()
        else:
            raise OwnLinesNotWritten(self, operation)

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name on lines, its section's heading in a document that describes the domain, and in each link of the
        document that opens the heading (``BoundedContextMap.renamed``), since a link left opening the old heading
        loses what it joins at the next read; and have the knowledge graph call it name with them. A file that heads no
        section, or a document whose changed line cannot be found, refuses it (*OwnLinesNotWritten*)."""
        node = self._graph_node
        reading = node.practice.reading
        place = lines.place or Location(node.source.file, node.source.start_line)

        def taken() -> None:
            NodeNames(reading.in_graph).call(node, name)

        if not reading.describes_the_domain(Path(reading.root) / place.file) or not reading.document_edited(node, place.file, lambda sections: sections.renamed(place.line, name), taken):
            raise OwnLinesNotWritten(self, "rename")

    def span_taken(self, moved: Any, operation: str, arguments: dict[str, Any]) -> None:
        """Have the knowledge graph take what the edit wrote as a read of the section gives it, read back through the
        document's adapter; as any node takes it when its section is not in the file its tools named it by."""
        lines = self.span_lines_edited(self.persisted_on.file_texts, self._own_place, operation)
        read = self.span_read(lines.text, type(self._document_adapter()))
        if read is None:
            super().span_taken(moved, operation, arguments)
            return
        # A context's description stays in its document: a read of the document gives its node none.
        for fact in (each for each in arguments if each in self.graph_facts):
            moved.fact_given(self._graph_node, fact, getattr(read, fact))

    def _document_adapter(self) -> BoundedContextMap:
        """The adapter of the DDD document, the format that writes a context or an aggregate as a section."""
        return self._graph_node.practice.formats.adapter_class("markdown")()

    @mcp
    @agent_tool
    def rename(self, name: str) -> SectionNode:
        """Rename this context or aggregate as any node is renamed (``PersistentNode.rename``), then in each other
        document that still heads it by its old name, such as the bounded-context map beside the domain model, which a
        read joins to the same node; answer it. A document whose changed line cannot be found refuses the rename before
        any document or the graph is changed (*OwnLinesNotWritten*)."""
        _refuse_owner_in_name(f"renaming {self._graph_node.path}", name)
        node = self._graph_node
        reading, path = node.practice.reading, node.path

        def edit(sections: DescribedSections) -> None:
            sections.map.renamed(sections.headed_at(path), name)

        others = [file for file in reading.documents_heading(node, [path]) if file != Path(self.change_file).as_posix()]
        if not reading.documents_take(node, others, edit):
            raise OwnLinesNotWritten(self, "rename")
        with self._code_following([self.change_file, *others], self._folder_move_to_name(name)):
            with self.renamed_among_shared_names(name):
                renamed = PersistentNode.rename(self, name)
            for file in others:
                if not reading.document_edited(node, file, edit):
                    raise OwnLinesNotWritten(self, "rename")
        return renamed

    @contextmanager
    def _code_following(self, documents: list[str], move: AggregateFolderMove | None) -> Iterator[None]:
        """Run an edit of documents that renames or moves this section, then have the code of each aggregate it holds
        follow (*CodeOfSection*), its folder by move when it goes to another; when the edit or the code fails, every
        document, each context's own file and the code are put back (*FilesOfEdit*)."""
        node = self._graph_node
        reading = node.practice.reading
        code = CodeOfSection(node, move)
        linking = [file for document in documents if reading.describes_the_domain(reading.root / document) for file in reading.files_linking(document)]
        with FilesOfEdit(reading.graph, [reading.root / file for file in [*documents, *linking, *code.files]], [reading.root / folder for folder in code.folders]).or_taken_back():
            yield
            # The path the edit left it at, where a read of its moved code puts a node of its own.
            path = node.path
            code.followed()
            self._added = next((each for each in reading.in_graph.nodes_at_path(path) if each.type == node.type), None)

    def _folder_move_to_name(self, name: str) -> AggregateFolderMove | None:
        """The move of this section's code its rename to name makes; none for a context, which its own file names, not
        its folder."""
        return None


@language_adapter(language="typescript")
@agent_toolset
class Aggregate(SectionNode, Module):
    """Knows its root entity and its integrations. The entity loads invariant objects."""

    _semantic_type_name = "Aggregate"
    # The building blocks its section writes, each added by its own tool, such as new_entity or new_value_object, and taken
    # out by that block's remove.
    facts_not_edited = {"participants": "derived: the building blocks written in its section, each added by its new_ tool and taken out by its remove"}
    # What the aggregate keeps true, the paragraphs under its heading, which the graph saves and a description edit writes.
    graph_facts = (*Module.graph_facts, "description")

    def _folder_move_to_name(self, name: str) -> AggregateFolderMove | None:
        code = AggregateCode.of(self._graph_node)
        if code is None or code.folder_named(name) == code.folder:
            return None
        return AggregateFolderMove(code, code.folder_named(name), f"renaming {self._graph_node.path} to {name}").checked()

    def moved_under(self, parent: PersistentNode, before: str = "") -> SectionNode:
        """Move this aggregate as any section is (``SectionNode.moved_under``), with the folder of its code, when code
        declares its classes, to the folder of the bounded context it goes to; one that has no folder for it is refused
        before any line is written (*AggregateRuleBroken*)."""
        move = self.move_checked(parent, before)
        node, code = self._graph_node, AggregateCode.of(self._graph_node)
        reading = node.practice.reading
        place = reading.document_place(node)
        if code is None or place is None or move.changes_nothing:
            return super().moved_under(parent, before)
        edit = f"moving {node.path} to {move.parent.path}"
        holder = reading.context_folder(move.parent)
        if holder is None:
            raise AggregateRuleBroken(edit, f"its code is in {code.folder}, and {move.parent.path} has no folder of its own for it to go to")
        to = (PurePosixPath(holder) / PurePosixPath(code.folder).name).as_posix()
        leaves = reading.context_folder(reading.in_graph.edge_index.direct_parent(node)) != holder
        with self._code_following([place.file], AggregateFolderMove(code, to, edit).checked() if leaves else None):
            super().moved_under(parent, before)
        return self

    @mcp
    @agent_tool
    def move_after(self, other: Aggregate) -> Aggregate:
        """Move this aggregate to just after other under the same parent, last when other is the last there: its move
        before other, then other's move before it, each kept as a move before (``PersistentNode.moved_after``)."""
        return self.moved_after(other)

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: Aggregate) -> Aggregate:
        """Move this aggregate to just before other under the same parent, with every node headed under it, in each
        document that heads them both, such as the domain model and the bounded-context map, and answer it; one no
        document heads moves as any node does (``PersistentNode.moved_before``). Other under another parent, or headed
        under another section in one of the documents, is refused before any document or the graph is changed
        (*OwnLinesNotWritten*): every document is checked to take the move before any is written (``documents_take``)."""
        node, before = self._graph_node, other._graph_node
        reading = node.practice.reading
        files = reading.documents_heading(node, [node.path, before.path])
        if not files:
            return self.moved_before(other)
        edges = reading.in_graph.edge_index
        if edges.direct_parent(node) is not edges.direct_parent(before):
            raise OwnLinesNotWritten(self, "move_before")

        def edit(sections: DescribedSections) -> None:
            moving, beside = sections.headed_at(node.path), sections.headed_at(before.path)
            if moving.parent is not beside.parent:
                raise OwnLinesNotWritten(self, "move_before")
            moving.parent.aggregates.remove(moving)
            moving.parent.put_aggregate(moving, beside)

        def taken() -> None:
            MovedInGraph(reading.in_graph, node.source.file).made(node.path, before.path)

        if not reading.documents_take(node, files, edit):
            raise OwnLinesNotWritten(self, "move_before")
        for at, file in enumerate(files):
            if not reading.document_edited(node, file, edit, taken if at == 0 else None):
                raise OwnLinesNotWritten(self, "move_before")
        return self

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Aggregate:
        """Take this aggregate and every node headed under it out of its markdown file and off the knowledge graph, and
        answer it (``PersistentNode.removed``)."""
        return self.removed()

    @mcp
    @agent_tool
    @persisted
    def edit_description(self, description: str) -> Aggregate:
        """Write description as what this aggregate keeps true under its heading in its markdown file, by rendering its
        section through the document's adapter, every other line as it was, and answer it (``PersistentNode.rendered``)."""
        return self.rendered("edit_description", description=description)

    movable_under = ("BoundedContext",)
    child_kinds = {
        "EntityRoot": {"identity": str, "description": str},
        "Entity": {"identity": str, "description": str},
        "ValueObject": {"description": str},
        "Repository": {"description": str},
        "Factory": {"creates": str, "description": str},
        "Specification": {"judges": str, "description": str},
        "DomainService": {"works_on": list[str], "description": str},
        "DomainEvent": {"payload": list[str]},
    }
    document_edits = frozenset({"move_under", "link", "unlink", "relink", "set_dependencies"}) | {f"new_{Name(kind).snake}" for kind in child_kinds}
    tool_details = {
        "new_entity_root": "It is the only way into the aggregate, which has one; identity is the property that names it, such as `orderId: OrderId`.",
        "new_entity": "Identity is the property that names it, such as `paymentId: PaymentId`. It is refused in an aggregate whose classes code declares, since no tool writes its class in code yet.",
        "new_value_object": "It is refused in an aggregate whose classes code declares, since no tool writes its class in code yet.",
        "new_repository": "It keeps the aggregate's root and is called after it, such as `OrderRepository`; an aggregate has one.",
        "new_factory": "Creates is the path of the root it creates, this aggregate's when it is left out. In an aggregate whose classes code declares, its class is declared in that code too, after the aggregate's classes.",
        "new_specification": "Judges is the path of the entity or value object it judges, this aggregate's root when it is left out; an entity inside another aggregate is refused, since that aggregate is entered only by its root. In an aggregate whose classes code declares, its class is declared in that code too, after the aggregate's classes.",
        "new_domain_service": "Works_on lists the path of each aggregate it works on, whose root its operation is handed. In an aggregate whose classes code declares, its class is declared in that code too, after the aggregate's classes.",
        "new_domain_event": "It is a fact in the past tense, such as `OrderPlaced`, which this aggregate publishes; payload declares each property it carries, such as `orderId: OrderId`.",
        "link": "It is an integration from this aggregate to one of another bounded context, written under `Integrations:`; context-mapping.edit_field then writes its pattern and what crosses.",
        "relink": "The integration keeps its pattern and its other fields.",
    }

    @mcp
    @agent_tool
    def change_root(self, entity: str) -> Aggregate:
        """Make the entity at the path entity, one this aggregate holds, its root, the one way into it, and every root it
        has until now an entity inside it, on their cards and in their code; answer the aggregate. Naming one of two
        roots an aggregate holds keeps that one and makes the other an entity. Its repository keeps the new root, and one
        called after the old root is called after the new. A path that is no entity or root of this aggregate, and a
        repository name another block of it already has, are refused before any line is written (*AggregateRuleBroken*),
        so a refusal never leaves the aggregate half changed."""
        held = self.persisted_on.edges.direct_children(self._graph_node)
        becoming = next((each for each in held if each.path == LinkText(entity).path), None)
        roots = [each for each in held if each.type == "EntityRoot"]
        if becoming is not None and roots == [becoming]:
            return self
        if becoming is None or becoming.type not in ("Entity", "EntityRoot"):
            raise AggregateRuleBroken("change_root", f"{entity!r} is no entity of {self.graph_path}; add it with aggregate.new_entity, or make a value object an entity with domain-class.set_stereotypes")
        leaving = [each for each in roots if each is not becoming]
        repository_kept = self._repository_kept(AggregateParts(self._graph_node).repository, leaving, becoming, held)
        for path, is_root in [(each.path, False) for each in leaving] + [(becoming.path, True)]:
            block = self._block_at(path)
            block._marked(root_marks(block.stereotypes_held, is_root))
        repository_kept()
        return self

    def _repository_kept(self, repository: Any, leaving: list[Any], becoming: Any, held: list[Any]) -> Callable[[], None]:
        """The edits that have repository, the aggregate's, keep becoming, the new root, once the roots are marked:
        the root it keeps of leaving, else whatever it keeps, relinked to becoming, or becoming linked when it keeps
        none; and called after becoming when it was called after the root it kept. Each is checked now, before any line
        is written (``_name_free_for``)."""
        if repository is None:
            return lambda: None
        kept = [edge.child for edge in self._graph_node.practice.reading.in_graph.edge_index.from_parent("accesses", repository)]
        was = next((each for each in leaving if each in kept), leaving[0] if leaving else None)
        old = next((each.path for each in kept if each in leaving), kept[0].path if kept else "")
        name, path, now, keeps_new = f"{becoming.name}Repository", repository.path, becoming.path, becoming in kept
        renamed = was is not None and repository.name == f"{was.name}Repository"
        if renamed:
            self._name_free_for(repository, name, held)

        def made() -> None:
            if old and not keeps_new:
                self._block_at(path).relink("accesses", old, now)
            elif not keeps_new:
                self._block_at(path).link("accesses", now)
            if renamed:
                self._block_at(path).rename(name)

        return made

    def _name_free_for(self, repository: Any, name: str, held: list[Any]) -> None:
        """Refuse change_root before any line is written when another block of the aggregate, one of held, is already
        called name, the name its repository takes after the new root (*AggregateRuleBroken*): a refusal after the roots
        were marked would leave the repository keeping the new root under the old root's name."""
        path = repository.path_named(name)
        taken = next((each for each in held if each is not repository and each.path == path), None)
        if taken is not None:
            raise AggregateRuleBroken("change_root", f"its repository {repository.path} is called after the root, so it would be called {name}, and {taken.path} already has that name; rename {taken.path} first")

    def _block_at(self, path: str) -> DomainClass:
        """The building block at path, named by this aggregate's file when that writes it, else by its own."""
        node = next(each for each in self._graph_node.practice.reading.in_graph.nodes_at_path(path) if each.type in BUILDING_BLOCK_KINDS)
        written = any(place.file == self.change_file for place in node.places.values())
        return DomainClass.from_graph_node(node, node.practice, self.change_file if written else node.source.file)

    def child_written(self, add: NodeAdd) -> Any:
        """Write the new building block or event add puts in this aggregate in the document that describes it, and have
        the knowledge graph take it; answer the graph's new node. A second root or repository is refused, and so is a
        repository, a factory or a specification with no root to keep, create or judge (*AggregateRuleBroken*), and an
        entity or a value object where code declares the aggregate's classes (*ClassNotYetCoded*). A factory, a
        specification, a domain service or an event that carries something is declared in that code too, after the
        aggregate's classes (*BlockInCode*). An event's name says what happened, and no other aggregate of the document publishes it
        (*EventName*)."""
        parts = AggregateParts(self._graph_node)
        parts.let_in(f"adding {add.name}", add.kind)
        parts.let_in_code(f"adding {add.name}", add.kind)
        if add.kind == "DomainEvent":
            EventName(add.name, self._graph_node, f"adding {add.name}").checked()
        card = None if add.kind == "DomainEvent" and not add.fields.get("payload") else self._card_of(add)
        place: list[str] = []

        def edit(sections: DescribedSections, line: int) -> None:
            described = sections.aggregate(line)
            place.extend(described.place_labels)
            if add.kind == "DomainEvent":
                described.publish(add.name)
            if card is not None:
                beside = sections.card(self._line_of(add.sibling)) if add.sibling is not None and add.sibling.type in BUILDING_BLOCK_KINDS else None
                described.put_card(card, beside)

        is_coded = add.kind in DECLARED_BESIDE_THE_AGGREGATE and card is not None
        code = parts.code_file if is_coded and not UnmarkedClass(self._graph_node, add.name, add.kind, parts.code_file).told else ""
        in_code = BlockInCode(self._graph_node, code).checked() if code else None
        with self.files_together([code] if code else []).or_taken_back():
            self.document_edited(f"new_{Name(add.kind).snake}", edit)
            if in_code is not None:
                in_code.declared(card, place)
        self._added = next(each for each in self.persisted_on.edges.direct_children(self._graph_node) if each.local_name == Name(add.name).kebab)
        return self._added

    def _left_in_code(self, change: NodeChange) -> list[str]:
        """The class code declares already by the name of the block or the event change adds, which change leaves as it
        is, in place of declaring a second; or the root of the aggregate, when nothing marks it, so the code has no place
        to declare the added one in."""
        kind = next((kind for kind in self.child_kinds if change.operation == f"new_{Name(kind).snake}" and kind in STEREOTYPES_OF_KIND), "")
        if not kind:
            return []
        name = str(change.arguments.get("name", ""))
        is_coded = kind in DECLARED_BESIDE_THE_AGGREGATE and (kind != "DomainEvent" or change.arguments.get("payload"))
        told = UnmarkedClass(self._graph_node, name, kind, AggregateParts(self._graph_node).code_file).told
        return told or (UnmarkedClass.left_without(self._graph_node, name) if is_coded else [])

    def _card_of(self, add: NodeAdd) -> DomainClass:
        """The card of the building block add names: its stereotypes, its description, and the members that state its
        identity, its payload or what it is linked to."""
        card = DomainClass.from_stereotypes(add.name, list(STEREOTYPES_OF_KIND[add.kind]))
        card.intent = str(add.fields.get("description", "")).strip()
        stated = [add.fields["identity"]] if add.fields.get("identity") else list(add.fields.get("payload") or ())
        card.properties = [self._property_declared(add.name, written) for written in stated]
        refused_when_twice(f"adding {add.name}", card.properties)
        links = next((each for each in self.links_written_by(add.kind).values() if isinstance(each, BlockLinks)), None)
        for target in self._linked_of(add, links):
            links.changed_on(card, LinkChange(into=links.name_of(target)))
        if add.kind == "Repository":
            root = AggregateParts(self._graph_node).root.name
            card.properties = [member_declared(f"+ << aggregation >> {variable_of(root)}s: Collection<{root}>")]
        return card

    @staticmethod
    def _property_declared(name: str, written: str) -> Property:
        """The property written declares; refused when it declares an operation (*AggregateRuleBroken*)."""
        member = member_declared(written)
        if not isinstance(member, Property):
            raise AggregateRuleBroken(f"adding {name}", f"{written!r} declares no property, such as `orderId: OrderId`")
        return member

    def _linked_of(self, add: NodeAdd, links: Any) -> list[Any]:
        """The nodes the new block add names is linked to: those its field names, else this aggregate's root for a block
        linked to one; refused when there is none, or a path leads to none the relation may (*AggregateRuleBroken*,
        *LinkNotWritable*)."""
        field = {"Factory": "creates", "Specification": "judges", "DomainService": "works_on", "Repository": ""}.get(add.kind)
        if field is None:
            return []
        given = add.fields.get(field) or []
        named = [given] if isinstance(given, str) else list(given)
        if not named and self._graph_node.schema.leads_to_one(add.kind, links.relation):
            root = AggregateParts(self._graph_node).root
            if root is None:
                raise AggregateRuleBroken(f"adding {add.name}", f"{self.graph_path} has no root yet; add it with aggregate.new_entity_root, or name what it {links.relation}")
            return [root]
        return [self._linkable(add, links, path) for path in named]

    def _linkable(self, add: NodeAdd, links: Any, path: str) -> Any:
        """The node at path the new block add names may be linked to; refused when there is none, or when the relation
        refuses it to a block of this aggregate, such as an entity inside another aggregate (*LinkNotWritable*)."""
        named = LinkText(path).path
        target = links.target_for_type(self, add.kind, named)
        if why := links.refused_for_type(self, add.kind, named) or links.refused_in(self._graph_node, target):
            raise LinkNotWritable(self, links.relation, path, why)
        return target

    @mcp
    @agent_tool
    @persisted
    def set_dependencies(self, dependencies: list[str]) -> Aggregate:
        """Have this aggregate depend on exactly the aggregates at the paths dependencies, each in another bounded
        context, by its integrations: one it does not write yet is added, one to any other aggregate is taken out, and
        one it keeps keeps its pattern and its other fields; answer the aggregate. A path no aggregate is at, or one in
        its own context, is refused before any line is written (*LinkNotWritable*)."""
        links = self.link_fields["mappedTo"]
        targets = [self._aggregate_at(path) for path in dependencies]
        for target in targets:
            if why := links.refused(self, target.path):
                raise LinkNotWritable(self, "mappedTo", target.path, why)
        gone = [each for each in links.led_to(self._graph_node) if each not in targets]
        new = [each for each in targets if each not in links.led_to(self._graph_node)]

        def edit(sections: DescribedSections, line: int) -> None:
            described = sections.aggregate(line)
            for each in gone:
                described.integrate_no_more(sections.aggregate(self._line_of(each)))
            for each in new:
                described.integrations.append(Integration.from_aggregate(sections.aggregate(self._line_of(each))))

        return self.document_edited("set_dependencies", edit)

    def _link_edited(self, edit: str, **arguments: str) -> Aggregate:
        """Make edit, one of the link tools' edits, on this aggregate's integrations in its document, once it is checked
        (*LinkEdit*)."""
        LinkEdit.from_arguments(self, edit, arguments).checked()
        links = self.link_fields[arguments["relation"]]
        taken_out, put_in = (arguments.get(name, "") for name in LINK_EDITS[edit])
        out = next((each for each in links.led_to(self._graph_node) if taken_out and each.path == LinkText(taken_out).path), None)
        target = links.target_of(self, LinkText(put_in).path) if put_in else None

        def edited(sections: DescribedSections, line: int) -> None:
            described = sections.aggregate(line)
            was = sections.aggregate(self._line_of(out)) if out is not None else None
            described.integrate_in_place(was, sections.aggregate(self._line_of(target)) if target is not None else None)

        return self.document_edited(edit, edited)

    def _section_moved(self, sections: DescribedSections, line: int, move: NodeMove) -> None:
        described = sections.aggregate(line)
        holder, sibling = sections.context(self._line_of(move.parent)), move.sibling
        described.parent.aggregates.remove(described)
        beside = sections.aggregate(self._line_of(sibling)) if sibling is not None and sibling.type == "Aggregate" else None
        described.group = beside.group if beside is not None else (holder.aggregates[-1].group if holder.aggregates else None)
        holder.put_aggregate(described, beside)

    def put_card(self, card: DomainClass, before: DomainClass | None = None) -> None:
        """Draw card just before before, one of this aggregate's cards, else last."""
        at = next((index for index, each in enumerate(self.classes) if each is before), len(self.classes))
        self.classes.insert(at, card)

    def events_listed(self, part: str) -> EventList:
        """Its list of part, the events it emits or those it reacts to; begun when its text writes none."""
        return self.event_lists.setdefault(part, EventList.begun(part))

    def publish(self, name: str) -> None:
        """Publish the event called name."""
        if self.root is None:
            self.open_root(self.name, [], [])
        event = DomainEvent(name, len(self.root.properties))
        event.emitted_by(self)
        self.root.properties.append(event)

    def reaches(self, integration: Integration, other: Aggregate) -> bool:
        """Whether integration, one of this aggregate's, reaches other: opens its heading, and not another's of its
        name."""
        return integration.reached is other if integration.reached is not None else integration.link.partition("#")[2] == other.anchor

    def integrate_no_more(self, other: Aggregate) -> None:
        """Take out this aggregate's integrations to other."""
        self.integrations = [each for each in self.integrations if not self.reaches(each, other)]

    def integrate_in_place(self, was: Aggregate | None, other: Aggregate | None) -> None:
        """Have the integration to was reach other, keeping its pattern and its other fields; with no was, integrate
        with other unless it does already; with no other, integrate with was no more."""
        if other is None:
            self.integrate_no_more(was)
            return
        held = next((each for each in self.integrations if was is not None and self.reaches(each, was)), None)
        if was is not other and any(self.reaches(each, other) for each in self.integrations):
            if was is not None:
                self.integrate_no_more(was)
            return
        if held is None:
            self.integrations.append(Integration.from_aggregate(other))
        else:
            held.retargeted(other)

    _belongs = {
        ("Entity", "Aggregate"),
        ("ValueObject", "Aggregate"),
        ("Repository", "Aggregate"),
        ("DomainService", "Aggregate"),
        ("DomainEvent", "Aggregate"),
        ("Factory", "Aggregate"),
        ("Specification", "Aggregate"),
        ("OoadClass", "Aggregate"),
    }

    def __init__(self, name: str = "", sequential_order: int = 0, graph: Graph | None = None, **kwargs) -> None:
        super().__init__(name, sequential_order, graph=graph)
        self.root = None
        self.integrations = []
        # The parts of the aggregate's section, its cards, arcs and events, in the order its document writes them, and
        # whether a render keeps that order and the order of the cards, as an edit of the document does.
        self.parts_order: list[str] = []
        self.keeps_order = False
        # Whether its document writes a line for its root, when it draws no card: an aggregate that names none yet
        # holds a root called as it is, which no line writes.
        self.names_root = False
        # The heading a sketch or a document groups this aggregate under, so every format keeps the grouping.
        self.group: str | None = None
        # The events the aggregate reacts to, which another aggregate's root emits.
        self.consumed_events: list[str] = []
        # The lists its text writes of the events it emits and reacts to, by which of the two, with a person's words.
        self.event_lists: dict[str, EventList] = {}
        # The path of each of its building blocks that code declares, which the knowledge graph gives a map drawn from
        # it (*GraphDomainMap*); the aggregate view draws a block designed at tactics only when code declares it.
        self.coded_blocks: set[str] = set()
        # The arrows a class drawing shows from one of its cards with no detail kept on them: the card and the arrow.
        self._drawn_arrows: list[tuple[DomainClass, Relationship]] = []

    # Code names an aggregate in the module line of each of its classes: `# === Ordering | custom · Order ===` above
    # them and `"""Module: Ordering | custom · Order"""` in each one's doc comment.
    code_shapes = ("· {name} ===", '· {name}"""')

    @classmethod
    def called(cls, name: str, description: str, root: str = "", identity: str = "") -> Aggregate:
        """A new aggregate called name that keeps description true, with the card of root, its root, when it is named,
        holding identity, the property that names it, when that is given; an identity with no root to name is refused
        (*AggregateRuleBroken*)."""
        if identity and not root:
            raise AggregateRuleBroken(f"adding {name}", f"identity {identity!r} names a root, and none is given")
        aggregate = cls(name, 1)
        aggregate.description, aggregate.keeps_order = description.strip(), True
        if root:
            card = DomainClass.from_stereotypes(root, ["Aggregate Root", "Entity"])
            card.properties = [cls._property_declared(root, identity)] if identity else []
            aggregate.classes.append(card)
        return aggregate

    def load_root(self) -> None:
        # The entity records this aggregate and loads its own invariant objects.
        if self.root is None:
            return
        self.take_root(self.root)
        self.root.load_invariant_objects()

    def take_root(self, entity: Entity) -> None:
        """Make the entity this aggregate's root, its only way in."""
        self.root = entity
        entity.is_root = True
        entity.aggregate = self

    def open_root(self, name: str, members: list[str], emitted: list[str]) -> None:
        """The root a document's or a drawing's lines name: an entity called name, holding the members listed under
        it, the single lower-case words among them its operations, and emitting the events named."""
        operations = [member for member in members if looks_like_operation(member)]
        self.root = Entity(name, 1, member_lines=[member for member in members if member and member not in operations])
        for operation in operations:
            self.root.operations.append(Operation(operation, len(self.root.operations) + 1))
        for event_name in emitted:
            event = DomainEvent(event_name, len(self.root.properties))
            event.producer = self
            self.root.properties.append(event)

    def take_drawn_root(self, members: list[str]) -> None:
        """The root a map drawing shows: the aggregate's own entity, holding the members listed under it."""
        self.open_root(self.name, members, [])
        self.load_root()

    def take_root_card(self) -> None:
        """At model fidelity the root is the <<Aggregate Root>> card, keeping the events the aggregate's lines named;
        each repository card collects that root."""
        root = self.root_card
        if root is None:
            return
        events = self.events
        self.take_root(root)
        self.root.properties.extend(event for event in events if event not in self.root.properties)
        for card in self.classes:
            if card.is_repository:
                card.accesses = self.root

    @property
    def root_card(self) -> DomainClass | None:
        """The card marked <<Aggregate Root>>, or made the aggregate's root; none at bounded-context fidelity."""
        return next((card for card in self.classes if card.is_root), None)

    @property
    def repository(self) -> DomainClass | None:
        """The card of the repository that keeps the root."""
        return next((card for card in self.classes if card.is_repository), None)

    @property
    def member_cards(self) -> list[DomainClass]:
        """The entities and values the root composes."""
        return [card for card in self.classes if not card.is_root and not card.is_repository]

    @property
    def ordered_cards(self) -> list[DomainClass]:
        """Root, then its repository, then members — the same order in every format."""
        roots = [card for card in self.classes if card.is_root]
        repositories = [card for card in self.classes if card.is_repository]
        return roots + repositories + self.member_cards

    @property
    def cards_written(self) -> list[DomainClass]:
        """The cards as its document writes them: in the order it holds them when a render keeps it, else the root,
        its repository and the members."""
        return list(self.classes) if self.keeps_order else self.ordered_cards

    def parts_written(self, parts: list[str]) -> list[str]:
        """parts, the parts of its section as a render orders them, in the order its document writes them when a render
        keeps it; a part the document does not write comes after the one it follows in parts."""
        if not self.keeps_order:
            return parts
        written = [part for part in self.parts_order if part in parts]
        for at, part in enumerate(parts):
            if part not in written:
                written.insert(written.index(parts[at - 1]) + 1 if at else 0, part)
        return written

    @property
    def events(self) -> list[DomainEvent]:
        """The domain events the root emits."""
        if self.root is None:
            return []
        return [item for item in self.root.properties if isinstance(item, DomainEvent)]

    @property
    def members(self) -> list:
        """What the root holds: the member cards at model fidelity, else the invariant objects its lines name."""
        if self.classes:
            return self.member_cards
        return list(self.root.invariant_objects) if self.root is not None else []

    @property
    def drawn_members(self) -> list[str]:
        """The members the map lists under the aggregate: what the root holds, without the root itself, prose, or
        operations."""
        if self.root is None:
            return []
        names = [item.name.split("//", 1)[0].split(" - ", 1)[0].strip() for item in self.members]
        seen = {self.root.name.split(" - ", 1)[0].strip().lower(), self.name.lower()}
        drawn: list[str] = []
        for name in names:
            if name and name.lower() not in seen and not self._looks_like_prose(name) and not looks_like_operation(name):
                seen.add(name.lower())
                drawn.append(name)
        return drawn

    def _looks_like_prose(self, line: str) -> bool:
        """A note or a sentence, not a member's name."""
        text = line.strip()
        if not text or text.lower().startswith("note:"):
            return True
        return ". " in text or text.endswith(".") or text[0].islower()

    @property
    def place_labels(self) -> list[str]:
        """Where the aggregate lives: each enclosing context's label, then its own name."""
        return [context.label for context in self.parent.enclosing_contexts] + [self.name]

    @property
    def code_place(self) -> str:
        """The aggregate's place as one module name, as a class model names the module that holds its classes."""
        return joined_module_path(self.place_labels)

    @property
    def module_path(self) -> str:
        """The aggregate as a module nested in its context's module: `Sales | custom/ShoppingCart`."""
        return f"{self.parent.module_path}{_PATH}{self.name}"

    def take_words_from(self, earlier: "Aggregate", drawn_in: dict[str, str]) -> None:
        """Keep the sentence, group, and consumed events it has, and take earlier's where it has none, as an aggregate
        read from a drawing takes what the document it is written onto held; what a root listed under it, as the
        bounded-context map writes it, says it is; and each card's words from the earlier card it writes again
        (``SamePlaces``), given the card each class of the document is drawn inside (drawn_in)."""
        self.description = self.description or earlier.description
        self.group = self.group or earlier.group
        self.consumed_events = self.consumed_events or list(earlier.consumed_events)
        self.event_lists = self.event_lists or earlier.event_lists
        self._take_root_words_from(earlier)
        held = SamePlaces(earlier.classes)
        for place, card in enumerate(self.classes):
            if (was := held.of(card, place)) is not None:
                card.take_words_from(was, drawn_in)

    def _take_root_words_from(self, earlier: "Aggregate") -> None:
        """A root listed under this aggregate, as the bounded-context map writes it, takes what earlier says the root
        is, its operations, the events it emits, and each member's line as earlier writes it."""
        was_root, root = earlier.root, self.root
        if was_root is None or root is None or self.classes:
            return
        root.intent = root.intent or was_root.intent
        root.operations = root.operations or list(was_root.operations)
        if not self.events:
            root.properties.extend(earlier.events)
        written = {_drawn_name(member.name): member.name for member in was_root.invariant_objects}
        for member in root.invariant_objects:
            member.name = written.get(_drawn_name(member.name), member.name)

    def take_class(self, oclass: OoadClass) -> None:
        """Hold a class read from a class model as the card of the building block it is, and the arcs it keeps as
        dependencies as this aggregate's integrations."""
        card = DomainClass.from_code(oclass)
        self.classes.append(card)
        arcs = (Integration.kept_by(dependency) for dependency in oclass.dependencies)
        self.integrations.extend(arc for arc in arcs if arc is not None)
        self._drawn_arrows.extend((card, item) for item in oclass.dependencies if item.label and not item.details)

    def read_arrows_across(self, homes: dict[str, "Aggregate"]) -> None:
        """Once every aggregate holds its classes, read each labelled arrow from one of its cards to a class of another
        aggregate, given the aggregate each class is in, as what it was drawn from: a call, when an operation of the
        card names the arrow, made by that operation to the class; otherwise an integration to the class, whose
        pattern is the arrow's label."""
        for card, arrow in self._drawn_arrows:
            target = homes.get(arrow.target)
            if target is None or target is self:
                continue
            caller = next((item for item in card.operations if item.name == arrow.label), None)
            if caller is None:
                self._integrate_with(target, arrow)
            elif arrow.target not in (callee.partition(".")[0].strip() for callee in caller.callees):
                caller.callees.append(arrow.target)

    def _integrate_with(self, target: "Aggregate", arrow: Relationship) -> None:
        reaches = (target.parent.name, target.name, arrow.target)
        if any((item.context, item.aggregate, item.entity) == reaches for item in self.integrations):
            return
        integration = Integration.from_aggregate(target)
        integration.entity, integration.pattern = arrow.target, arrow.label
        self.integrations.append(integration)

    def take_root_from_classes(self) -> None:
        """Once its cards are read from a class model: the relationships their types name, and the root card, else a
        root named after the aggregate."""
        self._infer_relationships()
        self.take_root_card()
        if self.root is None:
            self.root = Entity(self.name, 1)

    def write_classes_into(self, module: Module, as_aggregate_view: bool = False) -> None:
        """Write the aggregate into module as code holds it: each card a class kept in the aggregate's place, and the
        root alone when it has no cards. The aggregate view, the model fidelity's drawing, draws the repository inside
        its root's card, as the model fidelity lays an aggregate out, and leaves out each block the tactics fidelity
        designs, such as a factory, that code does not declare (``drawn_on_aggregate_view``); code keeps every block a
        class of its own."""
        cards = [card for card in self.ordered_cards if not as_aggregate_view or self.drawn_on_aggregate_view(card)]
        written = {id(card): card.write_into(module, self.place_labels) for card in cards}
        if as_aggregate_view:
            self._fold_into_root(module, written)
        if not module.classes and self.root is not None:
            self.root.write_into(module, self.place_labels)
        self._depend_across(module)

    def drawn_on_aggregate_view(self, card: DomainClass) -> bool:
        """Whether the aggregate view draws card: every block the model designs, and a block the tactics fidelity
        designs only when code declares it, so the view still matches the code it describes (aggregate-view-only)."""
        return card.tactical.kind() not in _DESIGNED_AT_TACTICS or card.node_path in self.coded_blocks

    def _fold_into_root(self, module: Module, written: dict[int, OoadClass]) -> None:
        """Draw each repository inside the root's class, below the root's operations, in place of a class of its own,
        however the document writes it."""
        root = self.root_card
        if root is None or root.is_repository:
            return
        for card in self.classes:
            if card.is_repository and id(card) in written:
                module.classes.remove(written[id(card)])
                written[id(root)].fold(written[id(card)])

    def _depend_across(self, module: Module) -> None:
        """Each class depends on the class of another aggregate its operations call, named by the calling operation,
        and the root on each class an integration reaches, the arc kept whole as that dependency."""
        local = {card.name for card in self.classes} | {self.name}
        for oclass in module.classes:
            for operation in oclass.operations:
                self._depend_on_callees(oclass, operation, local)
        if module.classes:
            module.classes[0].dependencies.extend(item.as_dependency() for item in self.integrations if item.target_name)

    def _depend_on_callees(self, oclass: OoadClass, operation: Operation, local: set[str]) -> None:
        """oclass depends on the class of another aggregate each of the operation's calls names, by the operation."""
        for callee in operation.callees:
            target = called_class(callee)
            if target and target not in local:
                oclass.arrows.depend_on(target, operation.name)

    def _infer_relationships(self) -> None:
        """Code holds `identity: Identity`, not `<< composition >>`: a member the aggregate holds is composed, and a
        repository's collection of the root is an aggregation."""
        for card in self.classes:
            for prop in card.plain_properties:
                prop.stereotype = prop.stereotype or self._relationship_named_by(card, prop)

    def _relationship_named_by(self, card: DomainClass, prop: Property) -> str:
        """The relationship a property's type names: an aggregation for a repository's collection of the root, a
        composition for a member the aggregate holds; none otherwise."""
        if card.is_repository and self._collects_a_root(prop):
            return "aggregation"
        named = pascal_type_names(prop.type_hint or "")
        if named and named[0] in {item.name for item in self.member_cards}:
            return "composition"
        return prop.stereotype

    def _collects_a_root(self, prop: Property) -> bool:
        """Whether prop's type is a collection of one of the aggregate's roots, not the root itself."""
        roots = {item.name for item in self.classes if item.is_root}
        return any(part in roots for part in pascal_type_names(prop.type_hint or "")) and prop.type_hint.strip() not in roots


@language_adapter(language="typescript")
@agent_toolset
class ContextMapping(DomainNode):
    """How one bounded context maps to another: a `Local → Remote` line its `.context/bounded-context.md` lists, on
    the line it sits on (its sequential order). Each side names an aggregate, alone or after the context that holds it
    (`Sales · cart`); the two sides are saved with the graph, so a reader of a graph opened from its save has them."""

    _semantic_type_name = "ContextMapping"
    graph_facts = ("local", "remote", *Integration.FIELDS)
    editable_fields = {field: str for field in Integration.FIELDS}
    document_edits = frozenset({"edit_field"})
    tool_details = {"edit_field": "The pattern is how the two contexts agree, such as `customer-supplier`; crosses is what passes between them, and integration the call that passes it."}
    # The aggregates it joins are the ones its integration is written under and links to; the mapping itself is that
    # integration, in the bounded context of its local aggregate, which aggregate.link adds and aggregate.unlink takes out.
    fact_tools = {"local": "aggregate.link", "remote": "aggregate.relink", "belongsTo": "aggregate.link"}
    # Its two sides are worked out from the integration the local aggregate writes, which goes with that aggregate's
    # section and is taken out of it with the remote one, or from the words of a `Local → Remote` line.
    facts_not_edited = dict.fromkeys(("local", "remote"), "derived: read from the integration or the line that names its two aggregates")

    def rename(self, name: str) -> "ContextMapping":
        """Refused, and no tool: a mapping is called by the two aggregates it joins, which the aggregate's link tools
        choose (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(self, "rename")

    def field_edited(self, field: str, text: str) -> "ContextMapping":
        """Write text as field of the integration that writes this mapping, the base class's ``edit_field`` tool."""
        FieldText(self, field, text).checked()
        node = self._graph_node

        def edit(sections: "DescribedSections", line: int) -> None:
            index = node.practice.reading.in_graph.edge_index
            local, remote = (index.from_parent(side, node)[0].child for side in ("local", "remote"))
            described, reached = (sections.aggregate(node.practice.reading.document_place(each).line) for each in (local, remote))
            setattr(next(each for each in described.integrations if described.reaches(each, reached)), field, text.strip())

        return self.document_edited("edit_field", edit)

    def __init__(self, local: str = "", remote: str = "", line: int = 0) -> None:
        super().__init__(f"{local} → {remote}", line)
        self.local = local
        self.remote = remote
        self.direction = self.crosses = self.integration = self.sync = ""
        # The integration pattern the mapping follows, when the document that lists it names one.
        self.pattern = ""

    @property
    def aggregate_names(self) -> dict[str, str]:
        """The aggregate each side names, by its side (`local`, `remote`): the last part of what the side writes."""
        return {side: TARGET_SEGMENT.split(written)[-1].strip() for side, written in (("local", self.local), ("remote", self.remote))}


class AggregateLink(NamedTuple):
    """An aggregate as a bounded context's file names it: the words of the link, the domain model it opens, written
    from the context's file, the anchor of the aggregate's heading there, and the line of the file the link is on."""

    name: str
    file: str
    anchor: str
    line: int


def _is_own_file(file: str) -> bool:
    """Whether file, a path, is the own file of the bounded context its folder is."""
    return PurePosixPath(Path(file).as_posix()).match(_OWN_FILE)


class ContextFile:
    """A bounded context's own file, `.context/bounded-context.md`, whose folder is the context in code. Its `# Title`
    names the context; under `Aggregates:` it names each aggregate as a link to that aggregate's heading in the domain
    model, which the Files app opens in place, as a story opens its scenarios; and each `Local → Remote` line is a
    context mapping. It never changes once made: the file naming a context's aggregates is a new one (``naming``)."""

    def __init__(self, text: str = "") -> None:
        self.text = text
        self._lines = text.splitlines()

    @property
    def title(self) -> str:
        """The context's name as the file's `# Title` gives it; empty for a file with no title."""
        found = _CONTEXT_TITLE.search(self.text)
        return found.group(1).strip() if found else ""

    def titled(self, name: str) -> "ContextFile":
        """The file naming the context name, every other line as it is: its title rewritten, or put in as its first line
        when it has none, where the folder named the context."""
        found = _CONTEXT_TITLE.search(self.text)
        if found is None:
            ending = "\r\n" if "\r\n" in self.text else "\n"
            return ContextFile(f"# {name}{ending}{ending}{self.text}")
        return ContextFile(f"{self.text[:found.start(1)]}{name}{self.text[found.end(1):]}")

    @property
    def line_count(self) -> int:
        return max(1, len(self._lines))

    @property
    def mappings(self) -> list[ContextMapping]:
        """Each `Local → Remote` line of the file, as the mapping it lists."""
        found = ((index, _CONTEXT_ARROW.match(line.strip())) for index, line in enumerate(self._lines, start=1))
        return [ContextMapping(match.group(1).strip(), match.group(2).strip(), index) for index, match in found if match is not None]

    @property
    def aggregate_links(self) -> list[AggregateLink]:
        """Each aggregate the file names as a link to a heading. A link in a sentence, or to a whole file, names none."""
        found = ((index, _AGGREGATE_LINK.match(line)) for index, line in enumerate(self._lines, start=1))
        return [AggregateLink(*match.groups(), index) for index, match in found if match is not None]

    def naming(self, context: "BoundedContext", domain_model: str) -> "ContextFile":
        """The file naming each of context's aggregates as a link to its heading in domain_model, the domain model's
        path as written from this file: every other line the file holds is kept, and an aggregate it named in plain
        words or by an earlier link is named once, by the new link. A file with no text is written new, with the
        context's title and what the domain model says the context is."""
        links = [_AGGREGATES_LABEL, *(f"- [{aggregate.name}]({domain_model}#{aggregate.anchor})" for aggregate in context.aggregates)]
        if not self.text.strip():
            opening = [f"# {context.name}", "", *([context.description, ""] if context.description else [])]
            return ContextFile("\n".join([*opening, *links]) + "\n")
        named = {aggregate.name for aggregate in context.aggregates}
        kept = [line for line in self._lines if not self._names_an_aggregate(line, named)]
        at = self._aggregates_at(named)
        above = "\n".join(kept[:at]).rstrip("\n").splitlines()
        below = "\n".join(kept[at:]).strip("\n").splitlines()
        return ContextFile("\n".join([*above, "", *links, *(["", *below] if below else [])]) + "\n")

    def _names_an_aggregate(self, line: str, named: set[str]) -> bool:
        """Whether line is one the aggregates' links replace: their label, a link to an aggregate's heading, or a list
        entry that is the name of one of the context's aggregates."""
        written = line.strip()
        return written == _AGGREGATES_LABEL or _AGGREGATE_LINK.match(line) is not None or (written[:1] in ("-", "*") and written[1:].strip() in named)

    def _aggregates_at(self, named: set[str]) -> int:
        """How many of the lines kept come before the aggregates: those above where the file named them before, else
        those above its first context mapping, else all of them."""
        replaced = [self._names_an_aggregate(line, named) for line in self._lines]
        if any(replaced):
            return replaced.index(True)
        return next((index for index, line in enumerate(self._lines) if _CONTEXT_ARROW.match(line.strip())), len(self._lines))


@language_adapter(language="typescript")
@agent_toolset
class BoundedContext(SectionNode, Module):
    """A module of aggregates. A nested context is a context whose parent is a context."""

    _semantic_type_name = "BoundedContext"
    _belongs = {
        ("Aggregate", "BoundedContext"),
        ("BoundedContext", "BoundedContext"),
    }
    aggregate_type: type[Aggregate] = Aggregate
    """The aggregates this context opens: each format's context names its own format's aggregate."""
    # The graph keeps who owns the context, which its label writes after its name, so a drawing's ids are known.
    graph_facts = (*Module.graph_facts, "owner")
    child_kinds = {"Aggregate": {"description": str, "root": str, "identity": str}, "BoundedContext": {"owner": str, "description": str}}
    movable_under = ("BoundedContext",)
    document_edits = frozenset({"new_aggregate", "new_bounded_context", "new_context_after", "move_under", "move_to_top", "set_dependencies"})
    fact_tools = {"mappedTo": "aggregate.link"}
    tool_details = {
        "new_aggregate": "Its description is what the aggregate keeps true; its root is the name of the entity that is its only way in, given a card at the model fidelity; identity is the property that names the root, such as `orderId: OrderId`, as aggregate.new_entity_root takes it, and needs a root.",
        "new_bounded_context": "It is nested in this one; its owner is who keeps it, such as `custom` or a vendor.",
    }

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> BoundedContext:
        """Take this bounded context, every context nested in it and everything headed under each out of its markdown
        file and off the knowledge graph, and answer it (``PersistentNode.removed``)."""
        self._code_gone_first()
        node, reading = self._graph_node, self._graph_node.practice.reading
        held = [each for each in reading.in_graph.nodes("BoundedContext") if each is node or each.path.startswith(f"{node.path}/")]
        files = {place.file for each in held if (place := reading.document_place(each)) is not None} | {each.source.file for each in held}
        with FilesOfEdit(reading.graph, [reading.root / file for file in sorted(files) if (reading.root / file).is_file()]).or_taken_back():
            for nested in [each for each in self.persisted_on.edges.direct_children(node) if each.type == "BoundedContext"]:
                BoundedContext.from_graph_node(nested, node.practice).remove()
            return self.removed()

    def removed(self) -> SectionNode:
        """Take this context out as any section is (``SectionNode.removed``); one read from its own file goes from the
        document that heads it, and its own file, which marks the folder as a context, goes with it."""
        node, reading = self._graph_node, self._graph_node.practice.reading
        if not _is_own_file(node.source.file):
            return super().removed()
        self._code_gone_first()
        place = reading.document_place(node)
        if place is not None:
            aggregates = [each for each in reading.in_graph.nodes("Aggregate") if each.path.startswith(f"{node.path}/") and reading.document_place(each) is not None]
            lines = [self._line_of(each) for each in aggregates]

            def edit(sections: DescribedSections, line: int) -> None:
                described = sections.context(line)
                sections.map.let_go([sections.aggregate(each) for each in lines])
                sections.map.contexts.remove(described)

            self.document_edited("remove", edit)
        own = Path(reading.root) / node.source.file
        reading.graph.file_texts.write_held()
        reading.graph.file_texts.take_away(own)
        if not any(own.parent.iterdir()):
            own.parent.rmdir()
        reading.graph.reads.refresh([str(own), *([str(Path(reading.root) / place.file)] if place is not None else [])], checks=False)
        return self

    def _refuse_beside(self, parent: Any, beside: list[Any], name: str) -> None:
        """Refuse a context called name after this one, in plain words (*NodeAddRefused*): one with no name, or a name a
        context beside it has, held by parent, the context around them or the top of the domain model."""
        called = Name(name).kebab
        taken = next((each for each in beside if called and each.local_name == called), None)
        holder = "the domain model" if parent is self._graph_node.practice.reading.in_graph.root else parent.name
        why = "it needs a name" if not called else f"{holder} already holds a bounded context called {taken.name}" if taken is not None else ""
        if why:
            raise NodeAddRefused(self, "BoundedContext", name, why, place=f"after {self._graph_node.name}")

    @mcp
    @agent_tool
    @persisted
    def new_context_after(self, name: str, owner: str = "", description: str = "") -> BoundedContext:
        """Add a bounded context called name, kept by owner and described by description, after this one, under the
        context that holds this one when one does; answer this context. A name already held there is refused before any
        line is written (*NodeAddRefused*)."""
        node = self._graph_node
        parent = self.persisted_on.edges.direct_parent(node)
        beside = self.persisted_on.edges.direct_children(parent)
        self._refuse_beside(parent, beside, name)
        _refuse_owner_in_name("new_context_after", name)

        def edit(sections: DescribedSections, line: int) -> None:
            described = sections.context(line)
            added = BoundedContext.called(name, owner, description)
            added.part_of, added.holder = described.part_of, described.holder
            sections.map.put_context(added, sections.map.context_after_nested(described))

        self.document_edited("new_context_after", edit)
        self._added = next(each for each in self.persisted_on.edges.direct_children(parent) if each.local_name == Name(name).kebab)
        return self

    @mcp
    @agent_tool
    @persisted
    def move_to_top(self) -> BoundedContext:
        """Take this bounded context, with everything under it, out of the context it is nested in, so no context holds
        it, and answer it; one already in none is left as it is."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        if in_graph.edge_index.direct_parent(node) is in_graph.root:
            return self

        def edit(sections: DescribedSections, line: int) -> None:
            sections.context(line).nest_in(None)

        def taken() -> None:
            MovedInGraph(in_graph, node.source.file).made_under(node, in_graph.root)
            in_graph.edge_index.drop_edges([each for each in in_graph.edge_index.from_parent("belongsTo", node)])

        return self.document_edited("move_to_top", edit, taken)

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """The path its ``move_to_top`` gives it, its own last level alone, as no context holds it, for ``persisted`` to
        refuse when a context of its name stands at the top already (*NodeMovedOnto*); as any node's for every other
        edit."""
        if edit != "move_to_top":
            return super().path_moved_to(edit, arguments)
        return self._graph_node.local_name

    @mcp
    @agent_tool
    @persisted
    def set_dependencies(self, dependencies: list[str]) -> BoundedContext:
        """Have this context's aggregates depend on exactly the aggregates dependencies names, each written as the path
        of one of its aggregates, an arrow and the path of one in another context, `sales/order -> catalogue/book`:
        each aggregate's integrations are set as ``aggregate.set_dependencies`` sets them; answer the context. A line
        that names no such two aggregates is refused before any line is written (*LinkNotWritable*)."""
        node = self._graph_node
        own = [each for each in self.persisted_on.edges.direct_children(node) if each.type == "Aggregate"]
        reached: dict[str, list[str]] = {each.path: [] for each in own}
        links = self.links_written_by("Aggregate")["mappedTo"]
        for written in dependencies:
            local, _, remote = (part.strip() for part in written.replace("→", "->").partition("->"))
            if local not in reached:
                raise LinkNotWritable(self, "dependencies", written, f"it starts at none of this context's aggregates, {', '.join(reached) or 'of which it has none'}")
            aggregate = next(each for each in own if each.path == local)
            why = links.refused(Aggregate.from_graph_node(aggregate, node.practice, self.change_file), self._aggregate_at(remote).path)
            if why:
                raise LinkNotWritable(self, "dependencies", written, why)
            reached[local].append(remote)
        for aggregate in own:
            Aggregate.from_graph_node(aggregate, node.practice, self.change_file).set_dependencies(reached[aggregate.path])
        return self

    def renamed_on_own_lines(self, lines: NodeLines, name: str) -> None:
        """Write name as the `# Title` of the context's own file (``ContextFile.titled``), which names it; any other
        document heads it as a section (``SectionNode.renamed_on_own_lines``)."""
        file = (lines.place or self._graph_node.source).file
        if not _is_own_file(file):
            super().renamed_on_own_lines(lines, name)
            return
        texts = self.persisted_on.file_texts
        path = Path(self._source_root) / file
        named = ContextFile("".join(texts.of(path))).titled(name)
        lines.rewrite_file(named.text)
        self._graph_node.source.end_line = named.line_count

    def _section_moved(self, sections: DescribedSections, line: int, move: NodeMove) -> None:
        described, holder = sections.context(line), sections.context(self._line_of(move.parent))
        described.nest_in(holder)
        sibling = move.sibling
        if sibling is not None and sibling.type == "BoundedContext":
            sections.map.contexts.remove(described)
            sections.map.put_context(described, sections.context(self._line_of(sibling)))

    def child_written(self, add: NodeAdd) -> Any:
        """Write the new aggregate or nested context add puts under this one in the document that describes this
        context, whichever file its tools named it by, and have the knowledge graph take it; answer the graph's new
        node."""
        sibling, kind = add.sibling, add.kind
        _refuse_owner_in_name(f"new_{Name(kind).snake}", add.name)
        fields = {name: str(value).strip() for name, value in add.fields.items()}

        def edit(sections: DescribedSections, line: int) -> None:
            described = sections.context(line)
            if kind == "BoundedContext":
                added = BoundedContext.called(add.name, fields.get("owner", ""), fields.get("description", ""))
                added.nest_in(described)
                beside = sections.context(self._line_of(sibling)) if sibling is not None and sibling.type == kind else None
                sections.map.put_context(added, beside or sections.map.context_after_nested(described))
                return
            beside = sections.aggregate(self._line_of(sibling)) if sibling is not None and sibling.type == kind else None
            described.put_aggregate(Aggregate.called(add.name, fields.get("description", ""), fields.get("root", ""), fields.get("identity", "")), beside)

        self.document_edited(f"new_{Name(kind).snake}", edit)
        self._added = next(each for each in self.persisted_on.edges.direct_children(self._graph_node) if each.type == kind and each.local_name == Name(add.name).kebab)
        return self._added

    @classmethod
    def called(cls, name: str, owner: str, description: str) -> BoundedContext:
        """A new context called name, kept by owner and described by description, holding nothing."""
        context = cls(name, 1)
        context.owner, context.description = owner, description.strip()
        return context

    def put_aggregate(self, aggregate: Aggregate, before: Aggregate | None = None) -> None:
        """Hold aggregate just before before, one of its aggregates, else last."""
        at = next((index for index, each in enumerate(self.aggregates) if each is before), len(self.aggregates))
        self.aggregates.insert(at, aggregate)

    def __init__(self, name: str = "", sequential_order: int = 0, graph: Graph | None = None, **kwargs) -> None:
        if isinstance(name, Graph):
            graph = name
            name = "bounded context"
        super().__init__(name, sequential_order, graph=graph)
        self.owner = ""
        # The link to the heading of the context this one is nested in, as a document writes it; empty for one in none.
        self.part_of = ""
        # That context, in a map that holds each context where its document heads it.
        self.holder: BoundedContext | None = None
        self.contexts = ModelChildren(self, "contexts")
        self.aggregates = ModelChildren(self, "aggregates")
        self.context_file_lines = 1
        self.mappings: list[ContextMapping] = []
        # The aggregates the context's own file names as links to their headings in the domain model.
        self.aggregate_links: list[AggregateLink] = []
        # Why the context exists and what it must not do, as a sketch or a document notes it above its aggregates.
        self.notes: list[str] = []
        # The Clean Engineering module the context is built as, with the seam and constraint noted on it.
        self.module_name = ""
        self.module_notes: list[str] = []
        # The notes under each heading that groups aggregates, by that heading.
        self.group_notes: dict[str, list[str]] = {}

    @property
    def label(self) -> str:
        """The context's name, with its owner after `|` when it has one: `Customer | custom`."""
        return f"{self.name} | {self.owner}" if self.owner else self.name

    @property
    def heading_link(self) -> str:
        """A link to this context's `## Name | owner` heading, as a context nested in it names it."""
        return f"[{self.name}](#{self.anchor})"

    @property
    def heading_words(self) -> str:
        return self.label

    def nest_in(self, holder: BoundedContext | None) -> None:
        """Be part of holder, as the line under this context's heading says; of no context with none."""
        self.holder, self.part_of = holder, holder.heading_link if holder is not None else ""

    def is_opened_by(self, link: str) -> bool:
        """Whether link opens this context's heading, written with its owner or with its name alone."""
        found = _HEADING_LINK.match(link)
        return found is not None and found.group("anchor") in ((self.anchor,) if self.numbered_anchor else (self.anchor, heading_anchor(self.name)))

    def load_context_folder(self, folder: Path) -> None:
        """Read the folder that holds this context in code: its name is the title of `.context/bounded-context.md`,
        else the folder's own name, its context mappings are the `Local → Remote` lines that file lists, and it owns
        the facts every code folder carries."""
        file = ContextFile(text_at(folder / ".context" / "bounded-context.md"))
        self.name = file.title or folder.name
        self.context_file_lines = file.line_count
        self.mappings = file.mappings
        self.aggregate_links = file.aggregate_links
        self.source_facts.load_folder(folder)

    def context_file(self, domain_model: str, previous: str = "") -> str:
        """The text of this context's own file, naming each of its aggregates as a link to its heading in
        domain_model, the domain model's path as written from that file; previous is the file as it is now, whose
        other lines are kept."""
        return ContextFile(previous).naming(self, domain_model).text

    def take_words_from(self, earlier: "BoundedContext") -> None:
        """Keep the sentence, notes, module, and group notes it has, and take earlier's where it has none, as a context
        read from a drawing takes what the document it is written onto held."""
        self.description = self.description or earlier.description
        self.notes = self.notes or list(earlier.notes)
        self.module_name = self.module_name or earlier.module_name
        self.module_notes = self.module_notes or list(earlier.module_notes)
        self.group_notes = self.group_notes or dict(earlier.group_notes)

    def keep_note(self, text: str, group: str | None) -> None:
        """A note goes to the group it sits under, else the module, else the context."""
        if group:
            self.group_notes.setdefault(group, []).append(text)
        elif self.module_name:
            self.module_notes.append(text)
        else:
            self.notes.append(text)

    def append_context(self, context: "BoundedContext") -> None:
        self.contexts.append(context)

    def append_aggregate(self, aggregate: Aggregate) -> None:
        self.aggregates.append(aggregate)

    def aggregate_named(self, name: str) -> Aggregate:
        """This context's aggregate called name, opened the first time a class names it."""
        found = next((item for item in self.aggregates if item.name == name), None)
        if found is None:
            found = self.aggregate_type(name, len(self.aggregates) + 1)
            self.append_aggregate(found)
        return found

    @property
    def module_path(self) -> str:
        """The context as a module nested in the contexts around it: each enclosing context's label, joined by `/`."""
        return _PATH.join(context.label for context in self.enclosing_contexts)

    @property
    def every_aggregate(self) -> list[Aggregate]:
        """This context's aggregates, then those of every context nested in it."""
        found = list(self.aggregates)
        for child in self.contexts:
            found.extend(child.every_aggregate)
        return found

    @property
    def every_context(self) -> list["BoundedContext"]:
        """This context, then every context nested in it."""
        return [self] + [found for child in self.contexts for found in child.every_context]

    @property
    def enclosing_contexts(self) -> list["BoundedContext"]:
        """The contexts this one is nested in, outermost first, ending with this context."""
        parent = self.parent
        outer = parent.enclosing_contexts if isinstance(parent, BoundedContext) else []
        return outer + [self]


class BoundedContextMap(FormatAdapter):
    """The bounded contexts of a domain, each holding its aggregates and the contexts nested in it. Each format
    subclasses the map and names the context type it reads and writes, which names its own aggregate type; each
    context loads its own children."""

    bounded_context_type: type[BoundedContext] = BoundedContext
    # Whether the format writes each building block's card on lines of its own, as a document does, which one card's
    # edit renders (``card_read``); a drawing draws every card of an aggregate together.
    writes_cards_on_own_lines: bool = False

    def card_read(self, lines: list[str]) -> "DomainClass | None":
        """The building block lines, one card of the format, write; none for a format that writes no card on lines of
        its own, as a drawing draws every card of an aggregate together."""
        return None

    def card_rendered(self, card: "DomainClass") -> list[str]:
        """card's lines as the format writes one card; a format that writes no card on lines of its own refuses it."""
        raise NotImplementedError(f"{type(self).__name__} writes no card on lines of its own")

    def __init__(self) -> None:
        super().__init__()
        self.contexts: list[BoundedContext] = []
        # The map's own name, as its `# ` heading gives it; none for a map that names itself no title.
        self.title = ""
        # What a document writes round its title: the lines above it, such as front matter, and the lines between it
        # and the first bounded context, which say what the map is of.
        self.opening: list[str] = []
        self.description: list[str] = []
        # Whether the document writes a ``---`` rule between its contexts, as a person may write one above each
        # context after the first; a drawing holds no such rule.
        self.rules_between_contexts = False

    def append_context(self, context: BoundedContext) -> None:
        self.contexts.append(context)

    def renamed(self, section: BoundedContext | Aggregate, name: str) -> None:
        """Call section, a context or an aggregate of the map, name, and have each link of the map to its heading open it
        under that name: an integration that reaches it or an aggregate of it, and the line of each context nested in
        it. An event names its consumers by the aggregates themselves."""
        arcs = [(each, self.aggregate_reached_by(each)) for aggregate in self.every_aggregate for each in aggregate.integrations]
        nested = [each for each in self.contexts if isinstance(section, BoundedContext) and self.holder_of(each) is section]
        old, section.name = section.name, name
        for integration, reached in arcs:
            if reached is section:
                integration.target_renamed(old, section)
            elif reached is not None and reached.parent is section:
                integration.context_renamed(old, name)
        for context in nested:
            context.nest_in(section)

    def holder_of(self, context: BoundedContext) -> BoundedContext | None:
        """The context whose heading the line of context says it is part of opens; none for one that is part of none."""
        if context.holder is not None and any(each is context.holder for each in self.every_context):
            return context.holder
        return next((each for each in self.every_context if each is not context and each.is_opened_by(context.part_of)), None) if context.part_of else None

    def links_held(self) -> None:
        """Have each integration hold the aggregate its link opens, and each context the one it is part of, so each
        keeps it while an edit changes the headings."""
        for aggregate in self.every_aggregate:
            for integration in aggregate.integrations:
                integration.reached = self.aggregate_reached_by(integration)
        for context in self.every_context:
            context.holder = self.holder_of(context)

    def anchored(self, numbered: dict[int, str]) -> bool:
        """Give each context and aggregate the anchor numbered holds for it, by its model object, and have every link of
        the map open the heading it opened; whether an anchor changed. An event names its aggregates themselves."""
        sections = [*self.every_context, *self.every_aggregate]
        if all(each.numbered_anchor == numbered.get(id(each), "") for each in sections):
            return False
        self.links_held()
        for each in sections:
            each.numbered_anchor = numbered.get(id(each), "")
        for aggregate in self.every_aggregate:
            for integration in aggregate.integrations:
                if integration.reached is not None:
                    integration.link = f"#{integration.reached.anchor}"
        for context in self.every_context:
            if context.holder is not None:
                context.nest_in(context.holder)
        return True

    def let_go(self, aggregates: list[Aggregate]) -> None:
        """Take out what joins aggregates to the rest of the map: each integration to one of them, the events they emit
        with each place another aggregate lists one, and each of them among the consumers of an event."""
        emitted = {event.name for aggregate in aggregates for event in aggregate.events}
        for other in self.every_aggregate:
            for gone in aggregates:
                other.integrate_no_more(gone)
            other.consumed_events = [name for name in other.consumed_events if name not in emitted]
            for event in other.events:
                event.consumers = [each for each in event.consumers if not any(each is gone for gone in aggregates)]
        for gone in aggregates:
            if gone.root is not None:
                gone.root.properties = [each for each in gone.root.properties if not isinstance(each, DomainEvent)]

    def put_context(self, context: BoundedContext, before: BoundedContext | None = None) -> None:
        """Hold context just before before, one of the map's contexts, else last."""
        self.contexts.insert(next((at for at, each in enumerate(self.contexts) if each is before), len(self.contexts)), context)

    def context_after_nested(self, context: BoundedContext) -> BoundedContext | None:
        """The context the map holds after context and each context written after it as part of it, or of one of those;
        none when they are the map's last."""
        at = next(index for index, each in enumerate(self.contexts) if each is context) + 1
        held = [context]
        while at < len(self.contexts) and any(self.holder_of(self.contexts[at]) is each for each in held):
            held.append(self.contexts[at])
            at += 1
        return self.contexts[at] if at < len(self.contexts) else None

    @property
    def every_aggregate(self) -> list[Aggregate]:
        """Every aggregate on the map, those in nested contexts included."""
        return [aggregate for context in self.contexts for aggregate in context.every_aggregate]

    @property
    def every_context(self) -> list[BoundedContext]:
        """Every context on the map, each before the contexts nested in it."""
        return [found for context in self.contexts for found in context.every_context]

    @property
    def holds_document_words(self) -> bool:
        """Whether the format this map was read from holds a document's words: the sentence under a heading, a note,
        an invariant, an integration's fields, the events. A drawing holds none of them."""
        return True

    def aggregate_reached_by(self, integration: Integration) -> Aggregate | None:
        """The aggregate an integration reaches: the one it holds, as the drawing's arrow it was read from points at it,
        else the one whose heading its link opens; none for an integration that writes its target in plain words, since
        words name no heading."""
        if integration.reached is not None and any(item is integration.reached for item in self.every_aggregate):
            return integration.reached
        anchor = integration.link.partition("#")[2]
        return next((item for item in self.every_aggregate if anchor and item.anchor == anchor), None)

    @property
    def holds_classes_only(self) -> bool:
        """Whether the text this map read is a plain class model rather than a map: never, for a map of its own
        notation; a markdown map says so when its text names no aggregate."""
        return False

    def section_read(self, lines: list[str]) -> "BoundedContext | Aggregate | None":
        """The one bounded context or aggregate lines, its section in this format, write; none for a format that writes
        no node on a section of its own, as a drawing writes none."""
        return None

    def section_rendered(self, node: "BoundedContext | Aggregate") -> list[str]:
        """node's section as this format writes it, the lines a whole render writes for it; a format that writes no
        node on a section of its own refuses (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(node, "render")

    @property
    def has_class_cards(self) -> bool:
        """Whether the map is a domain model, whose aggregates hold classes, rather than a bounded context map."""
        return any(aggregate.classes for aggregate in self.every_aggregate)

    def context_at(self, labels: list[str]) -> BoundedContext:
        """The context a place's labels name, opened the first time: a nested context sits in the one before it."""
        holder: BoundedContextMap | BoundedContext = self
        for label in labels:
            name, _, owner = label.partition("|")
            context = next((item for item in holder.contexts if item.label == label.strip()), None)
            if context is None:
                context = self.bounded_context_type(name.strip(), len(holder.contexts) + 1)
                context.owner = owner.strip()
                holder.append_context(context)
            holder = context
        return holder

    def aggregate_at(self, path: str) -> Aggregate:
        """The aggregate a module path names, `Sales | custom/ShoppingCart`, opened the first time."""
        labels = path.split(_PATH)
        return self.context_at(labels[:-1]).aggregate_named(labels[-1])

    def wire_events(self, entries: list[str]) -> list[DomainEvent | None]:
        """Read each `Event: emitted by [Producer](#producer); consumed by [A](#a), B` entry of an event map onto its
        producer's root; answer the event each entry wires, none for one that names its producer in words."""
        wiring = _EventWiring(self.every_aggregate)
        return [wiring.wire(entry) for entry in entries]

    def write_classes(self, model: CleanEngineeringModel, as_aggregate_view: bool = False) -> None:
        """Write this map into model, a Clean Engineering model of some format, as that format's own modules and
        classes: one module per aggregate, named by the aggregate's place, holding a class for each of its building
        blocks; the aggregate view draws each repository inside its root's class instead, and leaves out the blocks
        tactics designs that code does not declare."""
        modules: list[Module] = []
        for aggregate in self.every_aggregate:
            module = model.load_module(aggregate)
            module.name = aggregate.code_place
            module.sequential_order = len(modules) + 1
            aggregate.write_classes_into(module, as_aggregate_view)
            modules.append(module)
        model.modules = modules

    def read_class_model(self, model: CleanEngineeringModel) -> "BoundedContextMap":
        """Read a class model written as code or drawn as classes into this map, and return it: each class's place
        names its context and aggregate, which takes the class; classes with no place gather around the roots that
        hold them."""
        self.contexts = []
        unplaced = _UnplacedClasses(self._place_classes(model))
        for context_name, aggregate_name, oclass in unplaced.grouped():
            self.context_at([context_name]).aggregate_named(aggregate_name).take_class(oclass)
        for aggregate in self.every_aggregate:
            aggregate.take_root_from_classes()
        homes = {oclass.name: aggregate for aggregate in self.every_aggregate for oclass in aggregate.classes}
        for aggregate in self.every_aggregate:
            aggregate.read_arrows_across(homes)
        return self

    def _place_classes(self, model: CleanEngineeringModel) -> list[tuple[str, OoadClass]]:
        """Give each public class of model whose place names an aggregate to that aggregate; answer the rest, each with
        the name of the context its module gives it."""
        unplaced: list[tuple[str, OoadClass]] = []
        drawn = ((module, item) for module in model.modules for oclass in module.classes for item in (oclass, *oclass.folded))
        public = ((module, oclass) for module, oclass in drawn if not oclass.name.startswith("_"))
        for module, oclass in public:
            place = self._place_of(module, oclass)
            if place:
                self.context_at(place[:-1]).aggregate_named(place[-1]).take_class(oclass)
            else:
                unplaced.append((module.name or _DEFAULT_CONTEXT, oclass))
        return unplaced

    def _place_of(self, module: Module, oclass: OoadClass) -> list[str]:
        """Where a class read from a class model lives, its contexts' labels then its aggregate: the module path code
        names for it, else the module a class drawing keeps it in; none for a class with neither."""
        return next((list(place) for place in (oclass.module_path, module_path_in(module.name)) if len(place) >= 2), [])


class _UnplacedClasses:
    """Classes read from a class model with no place: each root, or each class nobody composes, opens an aggregate; the
    rest join the aggregate of the class that holds them. A class the business keeps in its own repository is an
    aggregate root."""

    def __init__(self, classes: list[tuple[str, OoadClass]]) -> None:
        self._classes = classes
        # Each class read once as DDD reads it, by the name a property's type or a repository's name gives it.
        self._tactical = {oclass.name: TacticalClass(oclass) for _context, oclass in classes}
        # The class that holds each held class, by the held class's name.
        self._holder: dict[str, str] = {}

    def grouped(self) -> Iterator[tuple[str, str, OoadClass]]:
        """Each class with its context and the name of the aggregate it joins: the class at the top of its holders."""
        for _context, oclass in self._classes:
            self._hold_composed_members(oclass)
            self._join_kept_root(oclass)
        for context, oclass in self._classes:
            yield context, self._top_holder(oclass.name), oclass

    def _hold_composed_members(self, oclass: OoadClass) -> None:
        """oclass holds each other class its properties' types name, unless that class is a root of its own."""
        for prop in oclass.properties:
            for target in pascal_type_names(prop.type_hint or ""):
                if self._is_member(target, oclass):
                    self._holder.setdefault(target, oclass.name)

    def _is_member(self, target: str, oclass: OoadClass) -> bool:
        found = self._tactical.get(target)
        return found is not None and target != oclass.name and found.kind() != "EntityRoot"

    def _join_kept_root(self, oclass: OoadClass) -> None:
        """A repository joins the root it keeps, the first class of the model its operations return, which becomes an
        aggregate root when nothing marks it yet; a repository that returns none of the model's classes joins none."""
        if not self._tactical[oclass.name].is_repository:
            return
        returned = (name for operation in oclass.operations for name in pascal_type_names(operation.return_type or ""))
        root = next((self._tactical[name] for name in returned if name in self._tactical and name != oclass.name), None)
        if root is None:
            return
        self._holder.setdefault(oclass.name, root.oclass.name)
        if not root.stereotypes:
            root.oclass.stereotypes = ["Aggregate Root", "Entity", *root.oclass.stereotypes]

    def _top_holder(self, name: str) -> str:
        top, seen = name, set()
        while top in self._holder and top not in seen:
            seen.add(top)
            top = self._holder[top]
        return top


# An aggregate an event map entry links to its heading: ``[Order](#order)``.
_HEADING_LINK = re.compile(r"^\[(?P<words>[^\]]*)\]\(#(?P<anchor>[^)\s]+)\)$")


class _EventWiring:
    """Reads the entries of an event map onto the roots of the aggregates that emit them: it holds the map's aggregates
    by the anchor of their headings, which an entry's links open, and the domain services consumers name in words, each
    made once per map."""

    def __init__(self, aggregates: list[Aggregate]) -> None:
        self._aggregates = {item.anchor: item for item in reversed(aggregates)}
        self._services: dict[str, DomainService] = {}

    def wire(self, entry: str) -> DomainEvent | None:
        """One `CartCheckedOut: emitted by [ShoppingCart](#shoppingcart); consumed by [Inventory](#inventory), Receipt`
        entry. The producer is the aggregate whose heading its link opens; an entry that names its producer in words
        wires nothing, since words name no heading. Answers the event it wires."""
        name, _, rest = entry.partition(":")
        emitted, _, consumed = rest.partition("consumed by")
        producer = self._linked(emitted.replace("emitted by", "").strip(" ;"))
        if producer is None or producer.root is None:
            return None
        event = self._event_of(producer, name.strip())
        for consumer in (part.strip() for part in consumed.split(",")):
            if consumer:
                event.consumers.append(self._consumer(consumer, len(event.consumers) + 1))
        return event

    def _linked(self, written: str) -> Aggregate | None:
        """The aggregate whose heading written, a link, opens; none for words."""
        link = _HEADING_LINK.match(written)
        return self._aggregates.get(link.group("anchor")) if link is not None else None

    def _event_of(self, producer: Aggregate, name: str) -> DomainEvent:
        """The event called name on the producer's root, added the first time, emitted by the producer."""
        event = next((item for item in producer.events if item.name == name), None)
        if event is None:
            event = DomainEvent(name, len(producer.root.properties))
            event.is_listed = False
            producer.root.properties.append(event)
        event.emitted_by(producer)
        return event

    def _consumer(self, written: str, order: int) -> Aggregate | DomainService:
        """The aggregate whose heading a consumer's link opens, else the domain service its words name, made once per
        map."""
        linked = self._linked(written)
        if linked is not None:
            return linked
        name = _HEADING_LINK.sub(r"\g<words>", written)
        if name not in self._services:
            self._services[name] = DomainService(name, order)
        return self._services[name]
