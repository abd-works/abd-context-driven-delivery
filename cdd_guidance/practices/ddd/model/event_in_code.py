"""A domain event as the code of the aggregate that publishes it declares it: a class of its own, which each edit of the
event writes with the document, so the domain model, the code and the knowledge graph say the same (card 593fe059c14b)."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports, annotations_of
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateParts, AggregateRuleBroken
from cdd_guidance.practices.ddd.model.block_in_code import BlockClassMove, BlockInCode
from harness.annotations.name import Name
from harness.graph.moved_in_graph import MovedInGraph

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.code_lines import CodeLines
    from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
    from harness.graph.graph import Node

# A constructor that declares each field by a parameter and does nothing else.
_DECLARES_FIELDS = re.compile(r"(?P<opens>\s*constructor\()(?P<given>\s*(?P<modifiers>(?:(?:public|protected|private|readonly)\s+)+).*)(?P<closes>\)\s*\{\s*\}\s*)", re.DOTALL)


class EventInCode:
    """*EventInCode* is event, one of the graph's, as the code of its aggregate declares it, before an edit of it: the
    class it is by (``isA``), or none. An edit of it is made of its own kind, such as *EventRenamedInCode*, checked as it
    is asked for, so one refused writes no line, and gives each file it may write (``files``), which is put back when
    the edit fails. This one, for an edit that changes no code, writes nothing."""

    def __init__(self, event: Node) -> None:
        self._event = event
        self._reading = event.practice.reading
        self._aggregate = self._reading.in_graph.edge_index.direct_parent(event)
        self._root = Path(self._reading.in_graph.source_root)
        # The class code declares the event as; none when no code does.
        self._declared = next((edge.child for edge in self._reading.in_graph.edge_index.from_parent("isA", event) if edge.child.source is not None), None)
        self._class = OoadClass.from_graph_node(self._declared, self._declared.practice) if self._declared is not None else None
        self._format = self._class.lines_format if self._class is not None else ""

    @property
    def files(self) -> list[str]:
        """Each code file the edit may write, by its path from the project."""
        return []

    def made(self) -> None:
        """Write the edit, once the document holds it, and have the graph read what it wrote again with the document,
        as a read of them all joins them."""
        if self.files:
            self._written()
            self._read_again()

    def _written(self) -> None:
        """Write the edit in each of its files."""

    def _lines_of(self, edit: str) -> CodeLines:
        """The lines its class is declared on, as they are now, for edit to write."""
        return self._class._written_by(self._format).span_lines_edited(self._class.persisted_on.file_texts, None, edit)

    def _read_again(self) -> None:
        graph, document = self._reading.graph, self._reading.document_place(self._aggregate).file
        graph.file_texts.write_held()
        graph.reads.refresh([str(self._root / file) for file in [*self.files, document]], apart=False, checks=False)


class EventRenamedInCode(EventInCode):
    """The event called name: its class, each import of it and each use an import gives it (*ClassReferences*)."""

    def __init__(self, event: Node, name: str) -> None:
        super().__init__(event)
        self._name = name
        self._files = self._checked_files() if self._class is not None else []

    def _checked_files(self) -> list[str]:
        """Each file the rename may write, each model document whose cards name the class among them, once every one of
        them can be read and the code has no class of the name already."""
        file, references = self._declared.source.file, self._class.references
        taken = next((each for each in self._declared.practice.reading.in_graph.nodes("OoadClass") if each.name == self._name and each.source is not None and each.source.file == file), None)
        if taken is not None:
            raise AggregateRuleBroken(f"renaming {self._event.path}", f"{file} line {taken.source.start_line} declares a class called {self._name} already")
        named = references.lines_renamed(self._format, self._class.name, self._name, self._class.code_references_in(self._format))
        carding = [path for path in references.every_model_document if any(self._class.name in line for line in references.document_lines(path))]
        return [file, *(written for path in (*named, *carding) if (written := references.relative(path)) != file)]

    @property
    def files(self) -> list[str]:
        return self._files

    def _written(self) -> None:
        self._class.rename(self._name)


class EventRemovedInCode(EventInCode):
    """The event taken out: its class, with its decorators and its doc comment. Refused while other code imports it, or
    makes one, since that code would no longer run (*AggregateRuleBroken*); a type that names it stays, as the document
    keeps the types that name a block taken out."""

    def __init__(self, event: Node) -> None:
        super().__init__(event)
        if self._class is not None:
            self._refused_while_read()

    @property
    def files(self) -> list[str]:
        return [self._declared.source.file] if self._declared is not None else []

    def _refused_while_read(self) -> None:
        """Refuse the removal while a line outside the class needs it, naming each such line."""
        references, file, name = self._class.references, self._declared.source.file, self._class.name
        needing = [other for path in sorted(references.importing_files()) if (other := references.relative(path)) != file]
        if _needs(self._lines_of("remove").file_without(), name, file):
            needing.append(file)
        if needing:
            raise AggregateRuleBroken(f"removing {self._event.path}", f"{', '.join(needing)} still reads its class {name}; take it out of there first")

    def _written(self) -> None:
        lines = self._lines_of("remove")
        MovedInGraph(self._declared.practice.reading.in_graph, self._declared.source.file).removed(self._declared.path)
        lines.taken_out_apart()


class EventPayloadInCode(EventInCode):
    """The event carrying the properties of card and no other: a field of its class for each, declared as card declares
    it, and every other field taken off, its methods as they were. The constructor that only stores each field stores
    these; one a person wrote more in keeps what it does, but for the fields taken off. An event its aggregate's code
    declares no class for yet is declared there (*BlockInCode*), once it carries something."""

    def __init__(self, event: Node, card: DomainClass) -> None:
        super().__init__(event)
        self._card = card
        self._beside = None
        code = AggregateParts(self._aggregate).code_file
        if self._class is None and code and card.properties:
            self._beside = BlockInCode(self._aggregate, code).checked()

    @property
    def files(self) -> list[str]:
        if self._beside is not None:
            return [self._beside.code]
        return [self._declared.source.file] if self._declared is not None else []

    def _written(self) -> None:
        if self._beside is not None:
            self._beside.declared(self._card, self._reading.place_labels(self._aggregate))
            return
        lines = self._lines_of("set_payload")
        imports = TypeImports(self._class, self._format, lines.place)
        told, needed = imports.told(lines.text, self._carrying(lines.text), False)
        if lines.rendered_over(lines.text, told):
            imports.put_in(needed)

    def _carrying(self, lines: list[str]) -> list[str]:
        """lines, those of the class, declaring the fields of card."""
        members = self._members(lines)
        constructor = members.read.constructor()
        stores_each = constructor is not None and _as_text(members.block(constructor.name)) == _as_text(self._storing(members.read.properties))
        if stores_each:
            members = self._members(members.taken_out(constructor.name))
        held = [each.name for each in members.read.properties]
        for carried in self._card.properties:
            if Name(carried.name).kebab not in [Name(each).kebab for each in held]:
                members = self._members(_handed_over(members, carried) or members.added(carried))
        # A name beginning with an underscore is the class's own, which its card does not show.
        for field in [each for each in held if not each.startswith("_")]:
            carried = next((each for each in self._card.properties if Name(each.name).kebab == Name(field).kebab), None)
            if carried is None:
                members = self._members(members.removed(field))
            elif carried.type_hint:
                members = self._members(members.redeclared(field, MemberDeclaration(field, False, carried.type_hint)))
        storing = self._storing(members.read.properties) if stores_each else []
        return members.put_in(storing, constructor) if storing else members.lines

    def _members(self, lines: list[str]) -> MemberLines:
        return MemberLines(self._class._written_by(self._format).span_read(lines, self._adapter), lines)

    def _storing(self, fields: list[Property]) -> list[str]:
        """The lines of the constructor the code's language writes for a class of fields, which stores each; none for no
        field."""
        declared = type(self._card).from_stereotypes(self._class.name, [])
        declared.properties = [Property(each.name, at, each.type_hint) for at, each in enumerate(fields)]
        written = self._members(BlockInCode.class_lines(declared, [], self._adapter))
        constructor = written.read.constructor()
        return written.block(constructor.name) if constructor is not None else []

    @property
    def _adapter(self) -> type:
        """The model of the language its class is written in."""
        return self._declared.practice.formats.adapter_class(self._format)


class EventMovedInCode(EventInCode):
    """The event published by publisher, another aggregate of its document: its class in the code that declares the
    classes of publisher, each import of it written again (*BlockClassMove*). Refused when no code declares one, since a
    read would put the event back in the aggregate whose folder its class stayed in."""

    def __init__(self, event: Node, publisher: Node) -> None:
        super().__init__(event)
        self._move = None
        self._joined = publisher
        self._left_labels = self._reading.place_labels(self._aggregate)
        if self._declared is not None:
            file = AggregateParts(publisher).file_for_class(f"moving {event.path} to {publisher.path}", self._declared.source.file)
            self._move = BlockClassMove(self._declared, file).checked()

    @property
    def files(self) -> list[str]:
        return self._move.files if self._move is not None else []

    def _written(self) -> None:
        self._move.made(self._left_labels, self._reading.place_labels(self._joined))


def _handed_over(members: MemberLines, field: Property) -> list[str]:
    """The lines of members with field declared by its constructor as that declares the others, where it does no more
    than that, such as `constructor(readonly orderId: OrderId) {}`; none for any other class."""
    constructor = members.read.constructor()
    block = "\n".join(members.block(constructor.name)) if constructor is not None else ""
    declares = _DECLARES_FIELDS.fullmatch(block)
    if declares is None:
        return []
    handed = f"{declares['given'].rstrip().rstrip(',')}, {' '.join(declares['modifiers'].split())} {field.name}: {field.type_hint or 'unknown'}"
    return "\n".join(members.lines).replace(block, f"{declares['opens']}{handed}{declares['closes']}", 1).split("\n")


def _needs(lines: list[str], name: str, file: str) -> bool:
    """Whether file, a code file of lines, needs the class called name to run: anywhere but in a type in Python, whose
    types are read as it loads unless it puts that off; where it makes one in another language."""
    if not file.endswith(".py"):
        return any(re.search(rf"(?<![\w$.]){re.escape(name)}\s*\(", line) for line in lines)
    tree = ast.parse("\n".join(lines))
    in_types = {id(node) for annotation in annotations_of(tree) for node in ast.walk(annotation)}
    read = any(isinstance(node, ast.Name) and node.id == name and id(node) not in in_types for node in ast.walk(tree))
    return read or PythonImports(lines, file).needs_as_it_loads(name)


def _as_text(lines: list[str]) -> str:
    """What lines say, however they are laid out."""
    return re.sub(r",(?=\))", "", re.sub(r"\s+", "", "".join(lines)))
